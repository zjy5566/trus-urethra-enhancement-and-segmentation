import os
import numpy as np
import SimpleITK as sitk
from scipy.ndimage import map_coordinates, gaussian_filter

class ProstateProject:
    """
    Core processor for loading medical images and performing 
    physical-space-aware image processing.

    This class handles the transition between physical coordinate systems (mm)
    and voxel-based array indexing, ensuring accurate anatomical measurement.
    """
    def __init__(self, file_path):
        """
        Initializes the processor by loading a GIPL/NIfTI volume.
        
        Key step: Reverses the SimpleITK spacing (X,Y,Z) to (Z,Y,X) to match 
        the NumPy array indexing convention for consistent gradient calculations.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        print(f"Reading file: {file_path}")
        image_itk = sitk.ReadImage(file_path)
        
        # Convert to NumPy: Shape (Z, Y, X)
        self.image = sitk.GetArrayFromImage(image_itk).astype(np.float32)
        
        # Adjust spacing for array consistency
        self.spacing = np.array(image_itk.GetSpacing())[::-1]
        print(f"Loaded. Size: {self.image.shape}, Spacing(Z,Y,X): {self.spacing}")

    @classmethod
    def from_array(cls, image, spacing=(1.0, 1.0, 1.0)):
        """Build a processor from an in-memory ``(Z, Y, X)`` volume.

        This constructor is intended for synthetic demonstrations and tests. It
        deliberately bypasses file I/O while applying the same validation and
        array conventions as :meth:`__init__`.
        """
        image = np.asarray(image, dtype=np.float32)
        spacing = np.asarray(spacing, dtype=float)

        if image.ndim != 3:
            raise ValueError("image must be a three-dimensional (Z, Y, X) array")
        if spacing.shape != (3,) or not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
            raise ValueError("spacing must contain three positive finite values in (Z, Y, X) order")

        instance = cls.__new__(cls)
        instance.image = image
        instance.spacing = spacing
        return instance

    def reslice_image(self, volume, center, normal, scale=1.0):
        """
        Performs Oblique Reslicing (MPR) to view the volume from any angle.
        
        Algorithm Logic:
        1. Coordinate System: Defines a local 2D plane (u, v) centered at 'center' 
           perpendicular to the 'normal' vector.
        2. Plane Construction: Uses cross-products to find orthogonal axes (u, v) 
           within the slicing plane.
        3. Sampling: Creates a grid of coordinates in 3D space and uses 
           'map_coordinates' with linear interpolation to sample voxel intensities.
        4. Cropping: Automatically trims empty (zero-intensity) borders to focus 
           on the sampled anatomy.
        """
        normal = np.array(normal) / np.linalg.norm(normal)
        
        # Construct orthogonal basis vectors for the slicing plane
        if abs(normal[0]) < 0.9:
            v_axis = np.cross(normal, [1, 0, 0])
        else:
            v_axis = np.cross(normal, [0, 1, 0])
        v_axis /= np.linalg.norm(v_axis)
        u_axis = np.cross(normal, v_axis)

        # Determine plane extent by projecting volume corners onto u-v axes
        Z, Y, X = volume.shape
        corners = np.array([[0,0,0], [Z,0,0], [0,Y,0], [0,0,X],
                            [Z,Y,0], [Z,0,X], [0,Y,X], [Z,Y,X]])
        rel_corners = corners - center
        u_pts = np.dot(rel_corners, u_axis)
        v_pts = np.dot(rel_corners, v_axis)
        u_min, u_max = np.min(u_pts), np.max(u_pts)
        v_min, v_max = np.min(v_pts), np.max(v_pts)

        # Generate sampling grid
        width = int((u_max - u_min) / scale)
        height = int((v_max - v_min) / scale)
        width, height = max(width, 10), max(height, 10)

        uu = np.linspace(u_min, u_max, width)
        vv = np.linspace(v_min, v_max, height)
        u_grid, v_grid = np.meshgrid(uu, vv)
        
        # Map 2D grid back to 3D volume indices
        coords = center + u_grid[..., None] * u_axis + v_grid[..., None] * v_axis
        
        # Linear interpolation to extract the slice
        res = map_coordinates(volume, coords.reshape(-1, 3).T, order=1, mode='constant', cval=0)
        res = res.reshape(height, width)

        # Crop to anatomical content
        mask = res > 0
        if np.any(mask):
            rows = np.any(mask, axis=1)
            cols = np.any(mask, axis=0)
            rmin, rmax = np.where(rows)[0][[0, -1]]
            cmin, cmax = np.where(cols)[0][[0, -1]]
            res_cropped = res[rmin:rmax+1, cmin:cmax+1]
        else:
            res_cropped = res

        return res_cropped

    def extract_3d_baseline(self, sigma_mm=1.0):
        """
        Baseline Gradient Magnitude enhancement. 
        Useful for edge detection but sensitive to speckle noise.
        """
        sigma_voxels = sigma_mm / self.spacing
        vol_smooth = gaussian_filter(self.image, sigma=sigma_voxels)
        
        grad_z, grad_y, grad_x = np.gradient(vol_smooth, self.spacing[0], self.spacing[1], self.spacing[2])
        magnitude = np.sqrt(grad_z**2 + grad_y**2 + grad_x**2)
        
        if np.max(magnitude) > 0:
            magnitude /= np.max(magnitude)
        return magnitude

    def compute_3d_sato_at_scale(self, volume, sigma_mm, alpha=0.5, multi_scale=None):
        """
        Implements the project's Sato-inspired response for tube-like features.
        
        Algorithm Logic:
        1. Hessian Matrix: Computes second-order derivatives to capture local curvature.
        2. Eigenvalue Analysis: Extracts eigenvalues (λ1, λ2, λ3) where
           |λ1| < |λ2| < |λ3|.
        3. Retained Response: Uses the positive λ2/λ3 branch for dark,
           valley-like tubes, with λ3 magnitude and sigma-squared scale
           normalization. This is a custom Sato-inspired formulation rather
           than an exact reproduction of a library Sato filter.
        4. Multi-scale Fusion: Uses Geometric Mean fusion to combine different 
           receptive fields, effectively suppressing background noise that 
           does not persist across scales.
        """
        def _single_scale_sato(vol, s_mm):
            s_vox = s_mm / self.spacing
            v_smooth = gaussian_filter(vol, sigma=s_vox)
            
            # Compute Hessian components
            dz, dy, dx = np.gradient(v_smooth, *self.spacing)
            dzz, dzy, dzx = np.gradient(dz, *self.spacing)
            dyz, dyy, dyx = np.gradient(dy, *self.spacing)
            dxz, dxy, dxx = np.gradient(dx, *self.spacing)
            
            h_elems = np.stack([
                np.stack([dxx, dxy, dxz], axis=-1),
                np.stack([dxy, dyy, dyz], axis=-1),
                np.stack([dxz, dyz, dzz], axis=-1)
            ], axis=-2)

            # Eigen-decomposition (sorted by absolute magnitude)
            eigvals = np.linalg.eigvalsh(h_elems.reshape(-1, 3, 3))
            eigvals = eigvals.reshape(vol.shape + (3,))
            
            idx = np.argsort(np.abs(eigvals), axis=-1)
            sorted_eig = np.take_along_axis(eigvals, idx, axis=-1)
            l2, l3 = sorted_eig[..., 1], sorted_eig[..., 2]
            
            # Sato tubeness formula
            ratio = np.divide(l2, l3 + 1e-6, out=np.zeros_like(l2), where=l3 > 0)
            resp = np.where((l3 > 0) & (l2 > 0), l3 * (np.clip(ratio, 0, 1) ** alpha), 0)
            return resp * (s_mm**2) # Scale normalization

        if multi_scale:
            if any(scale <= 0 for scale in multi_scale):
                raise ValueError("multi_scale values must be positive")
            print(f"Executing Multi-scale Fusion for: {multi_scale} mm")
            combined_response = np.ones_like(volume)
            for s in multi_scale:
                combined_response *= _single_scale_sato(volume, s)
            # Geometric mean fusion
            final_response = np.power(combined_response, 1.0/len(multi_scale))
        else:
            if sigma_mm <= 0:
                raise ValueError("sigma_mm must be positive")
            final_response = _single_scale_sato(volume, sigma_mm)

        if np.max(final_response) > 0:
            final_response /= np.max(final_response)
        return final_response
