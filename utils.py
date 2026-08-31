import numpy as np
import matplotlib.pyplot as plt
from scipy.ndimage import label, zoom
from scipy import stats
from matplotlib.widgets import Button

def calculate_slice_metric_roi(slice_2d, target_roi_box, bg_padding=15):
    """
    Calculates CNR and Background Noise (BN) using a specified target ROI
    and an expanded background region.
    
    Args:
        slice_2d: 2D numpy array (single slice).
        target_roi_box: List or tuple [y1, y2, x1, x2] defining the urethra.
        bg_padding: Pixels to expand from the target box to form the background.
        
    Returns:
        cnr: Contrast-to-Noise Ratio.
        bn: Background Noise (Coefficient of Variation).
    """
    h, w = slice_2d.shape
    y1, y2, x1, x2 = target_roi_box
    
    # 1. Extract Target ROI
    # Ensure coordinates are within image boundaries
    y1_t, y2_t = max(0, int(y1)), min(h, int(y2))
    x1_t, x2_t = max(0, int(x1)), min(w, int(x2))
    target_roi = slice_2d[y1_t:y2_t, x1_t:x2_t]
    
    # 2. Define Background ROI by padding the target box
    # We expand the target box to capture the surrounding anatomy
    by1, by2 = max(0, y1_t - bg_padding), min(h, y2_t + bg_padding)
    bx1, bx2 = max(0, x1_t - bg_padding), min(w, x2_t + bg_padding)
    background_window = slice_2d[by1:by2, bx1:bx2]

    # Remove the target pixels from the surrounding window. Including them in
    # both groups biases the background mean and variance toward the target.
    background_mask = np.ones(background_window.shape, dtype=bool)
    background_mask[
        y1_t - by1:y2_t - by1,
        x1_t - bx1:x2_t - bx1,
    ] = False
    background_roi = background_window[background_mask]
    
    # 3. Safety Check: Avoid calculation on empty/zero data
    if target_roi.size == 0 or background_roi.size == 0 or np.max(slice_2d) == 0:
        return np.nan, np.nan
        
    mu_t = np.mean(target_roi)
    mu_b = np.mean(background_roi)
    std_b = np.std(background_roi)
    
    # 4. Metric Calculations
    # CNR = |Mean_target - Mean_background| / Std_background
    cnr = abs(mu_t - mu_b) / (std_b + 1e-6)
    
    # BN (Background Noise) is often represented by the Coefficient of Variation: Std / Mean
    bn = std_b / (mu_b + 1e-6)

    return cnr, bn


def paired_ttest_direction(candidate, baseline, *, lower_is_better, alpha=0.05):
    """Run a paired two-sided t-test and interpret the observed direction.

    A small two-sided p-value establishes a difference, not an improvement by
    itself. This helper reports improvement only when the mean paired change is
    in the direction specified by ``lower_is_better``.
    """
    candidate = np.asarray(candidate, dtype=float)
    baseline = np.asarray(baseline, dtype=float)

    if candidate.shape != baseline.shape:
        raise ValueError("candidate and baseline must have matching shapes")

    valid = np.isfinite(candidate) & np.isfinite(baseline)
    candidate = candidate[valid]
    baseline = baseline[valid]
    if candidate.size < 2:
        raise ValueError("at least two finite paired observations are required")

    differences = candidate - baseline
    mean_change = float(np.mean(differences))

    # scipy reports an undefined statistic when every paired difference is
    # exactly zero. Treat that deterministic case as no difference.
    if np.all(differences == 0):
        t_stat, p_value = 0.0, 1.0
    else:
        t_stat, p_value = stats.ttest_rel(candidate, baseline)
        t_stat, p_value = float(t_stat), float(p_value)

    significant = bool(np.isfinite(p_value) and p_value < alpha)
    better_direction = mean_change < 0 if lower_is_better else mean_change > 0
    worse_direction = mean_change > 0 if lower_is_better else mean_change < 0

    if significant and better_direction:
        interpretation = "improvement"
    elif significant and worse_direction:
        interpretation = "worsening"
    else:
        interpretation = "no_significant_difference"

    return {
        "t_statistic": t_stat,
        "p_value": p_value,
        "mean_change": mean_change,
        "n_pairs": int(candidate.size),
        "significant": significant,
        "interpretation": interpretation,
    }


def calculate_connectivity_metrics(feature_volume, spacing, threshold=0.4):
    """
    Evaluates the structural integrity of the enhanced vessel/urethra through 
    Connected Component Analysis (CCA).

    Logic:
    1. Segmentation: Converts the continuous feature map into a binary mask 
       using a threshold to isolate potential urethral structures.
    2. Labeling: Identifies distinct 3D objects using a 26-connectivity 
       neighborhood (structure=np.ones((3,3,3))).
    3. LCR (Local Connectedness Ratio): Calculated as (size of largest component / 
       total size of all detected fragments). A higher LCR indicates a 
       more continuous and less fragmented segmentation.
    4. Physical Length: Estimates the longitudinal span (Max_Length_mm) of 
       the largest component along the Z-axis, adjusted by the image spacing.

    Returns:
        dict: Contains LCR, Fragment Count, and physical Z-length in mm.
    """
    # 1. Binarize the feature map
    binary_map = feature_volume > threshold
    if np.sum(binary_map) == 0:
        return {"LCR": 0, "Frag_Count": 0, "Max_Length_mm": 0}

    # 2. Identify 3D connected components
    labeled_array, num_features = label(binary_map, structure=np.ones((3,3,3)))
    component_sizes = np.bincount(labeled_array.ravel())
    
    # Check if any components exist besides background (index 0)
    if len(component_sizes) <= 1:
        return {"LCR": 0, "Frag_Count": 0, "Max_Length_mm": 0}
        
    actual_components = component_sizes[1:] 
    max_size = np.max(actual_components)
    total_size = np.sum(actual_components)
    
    # 3. Compute Metrics
    lcr = max_size / (total_size + 1e-6) # Ratio of largest part to total signal
    frag_count = num_features # Total number of isolated noise/vessel pieces
    
    # 4. Calculate the physical axial span of the dominant component
    max_label = np.argmax(component_sizes[1:]) + 1
    z_indices = np.where(labeled_array == max_label)[0]
    max_length_mm = (np.max(z_indices) - np.min(z_indices)) * spacing[0]

    return {
        "LCR": lcr,
        "Frag_Count": frag_count,
        "Max_Length_mm": max_length_mm,
        "Total_Voxels": total_size
    }

def calculate_urethra_3d_metrics(feature_volume, spacing):
    """
    Computes quantitative enhancement metrics by comparing the Signal of Interest (SOI)
    within a predefined urethral ROI against the surrounding anatomical background.

    Algorithm Logic:
    1. ROI Localization: Maps physical coordinates (in mm) of the expected urethral 
       location to voxel indices using the image spacing.
    2. Background Sampling: Defines a local background 'window' by padding the target 
       ROI (50 pixels). The background signal is derived by excluding the target voxels 
       from this window to avoid self-referencing.
    3. Contrast-to-Noise Ratio (CNR): Measures the distinctness of the urethra relative 
       to background variability (std_b).
    4. Weber Contrast: Quantifies the relative brightness difference between the urethra 
       and the average background intensity (mu_b).
    5. CV_Background (Background Noise): Calculates the Coefficient of Variation 
       in the background to assess noise suppression efficiency.

    Returns:
        dict: Statistical metrics including CNR, Weber Contrast, and Noise levels.
    """
    # 1. Coordinate Mapping: Convert mm-based ROI to voxel indices
    y_range, x_range, z_range = [40, 50], [42, 50], [20, 50]  
    
    y_start, y_end = int(y_range[0] / spacing[1]), int(y_range[1] / spacing[1])
    x_start, x_end = int(x_range[0] / spacing[2]), int(x_range[1] / spacing[2])
    z_start, z_end = int(z_range[0] / spacing[0]), int(z_range[1] / spacing[0])
    
    # Extract Target Region of Interest (ROI)
    target_data = feature_volume[z_start:z_end, y_start:y_end, x_start:x_end]
    
    # 2. Local Background Window Extraction (using 50-pixel padding)
    pad = 50
    bg_y_start, bg_y_end = max(0, y_start - pad), min(feature_volume.shape[1], y_end + pad)
    bg_x_start, bg_x_end = max(0, x_start - pad), min(feature_volume.shape[2], x_end + pad)
    bg_z_start, bg_z_end = max(0, z_start - pad), min(feature_volume.shape[0], z_end + pad)
    full_window = feature_volume[bg_z_start:bg_z_end, bg_y_start:bg_y_end, bg_x_start:bg_x_end]
    
    if target_data.size == 0 or full_window.size <= target_data.size:
        return {
            "Target_Data": target_data,
            "Target_Pixels": target_data.size,
            "CNR": np.nan,
            "Contrast": np.nan,
            "Background_Noise": np.nan,
            "Y_Slice_Range": (y_start, y_end),
            "X_Slice_Range": (x_start, x_end),
        }

    # 3. Statistical Calculation
    mu_t = np.mean(target_data) # Mean Target Intensity

    # Explicitly exclude the target box from the local background samples.
    background_mask = np.ones(full_window.shape, dtype=bool)
    background_mask[
        z_start - bg_z_start:z_end - bg_z_start,
        y_start - bg_y_start:y_end - bg_y_start,
        x_start - bg_x_start:x_end - bg_x_start,
    ] = False
    background_data = full_window[background_mask]
    if background_data.size == 0:
        mu_b, std_b = np.nan, np.nan
    else:
        mu_b = np.mean(background_data)
        std_b = np.std(background_data)
    
    # 4. Metric Derivation
    cnr = abs(mu_t - mu_b) / (std_b + 1e-6)
    weber_contrast = abs(mu_t - mu_b) / (mu_b + 1e-6)
    cv_bg = std_b / (mu_b + 1e-6) # Coefficient of Variation (Noise measure)
    
    return {
        "Target_Data":target_data,
        "Target_Pixels": target_data.size,
        "CNR": cnr,
        "Contrast": weber_contrast,
        "Background_Noise": cv_bg,
        "Y_Slice_Range": (y_start, y_end),
        "X_Slice_Range": (x_start, x_end)
    }

def visualize_features_3d_isotropic(feature_volume, spacing, threshold=0.3, max_points=150000):
    """
    Creates an interactive 3D scatter plot of the extracted features with isotropic 
    resampling and anatomical region isolation.

    Algorithm Logic:
    1. Isotropic Resampling: Adjusts for anisotropic voxel sizes (common in TRUS) by 
       interpolating the volume to a uniform resolution (min spacing). This prevents 
       geometric distortion in the 3D view.
    2. Thresholding & Subsampling: Isolates high-intensity candidate voxels and 
       randomly subsamples them to maintain a smooth frame rate (max_points) during 
       3D rotation.
    3. Coordinate Transformation: Converts voxel indices into physical units (mm) 
       to ensure the scale reflects actual prostate anatomy.
    4. ROI Boxing: Draws a red bounding box around the expected urethral region 
       based on clinical priors.
    5. Interactive Toggle: Implements a 'ToggleHandler' that switches between the 
       full-tissue view and the isolated urethral ROI for clear visualization of 
       enhancement quality.

    Returns:
        Interactive 3D plot with ROI filtering capabilities.
    """
    # 1. Isotropic Resampling (Normalize voxel dimensions)
    target_spacing = np.min(spacing)
    zoom_factors = spacing / target_spacing
    
    print(f"Resampling to isotropic {target_spacing:.2f}mm...")
    iso_volume = zoom(feature_volume, zoom_factors, order=1) # Linear interpolation
    
    # 2. Define Physical ROI (mm) for the Urethra
    y_bounds_mm = [40, 50]
    x_bounds_mm = [42, 50]
    z_bounds_mm = [20, 50]  

    # 3. Intensity-based point cloud extraction
    z_idx, y_idx, x_idx = np.where(iso_volume > threshold)
    
    # Data capping to prevent UI lag
    if len(z_idx) > 500000:
        indices = np.random.choice(len(z_idx), 500000, replace=False)
        z_idx, y_idx, x_idx = z_idx[indices], y_idx[indices], x_idx[indices]
    
    # Convert indices to physical space (mm)
    all_vals = iso_volume[z_idx, y_idx, x_idx]
    all_z_mm = z_idx * target_spacing
    all_y_mm = y_idx * target_spacing
    all_x_mm = x_idx * target_spacing

    # 4. Filter data for the "Isolate Urethra" view
    mask = (all_y_mm >= y_bounds_mm[0]) & (all_y_mm <= y_bounds_mm[1]) & \
           (all_x_mm >= x_bounds_mm[0]) & (all_x_mm <= x_bounds_mm[1]) & \
           (all_z_mm >= z_bounds_mm[0]) & (all_z_mm <= z_bounds_mm[1])
    
    filtered_z, filtered_y, filtered_x, filtered_vals = \
        all_z_mm[mask], all_y_mm[mask], all_x_mm[mask], all_vals[mask]

    # 5. Initialization of the 3D Plot
    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')
    plt.subplots_adjust(bottom=0.2)
    
    point_size = (target_spacing * 15)
    display_count = min(len(all_z_mm), max_points)
    idx = np.random.choice(len(all_z_mm), display_count, replace=False)
    
    # Initial display: Full point cloud
    scatter = ax.scatter(all_x_mm[idx], all_y_mm[idx], all_z_mm[idx], 
                        c=all_vals[idx], cmap='jet', s=point_size, 
                        alpha=0.5, edgecolors='none')

    # Utility: Draw the ROI Bounding Box
    def draw_box(ax, x_range, y_range, z_range, color='black'):
        # Drawing edges of the cuboid
        for z in z_range:
            ax.plot([x_range[0], x_range[1]], [y_range[0], y_range[0]], z, color=color)
            ax.plot([x_range[0], x_range[1]], [y_range[1], y_range[1]], z, color=color)
            ax.plot([x_range[0], x_range[0]], [y_range[0], y_range[1]], z, color=color)
            ax.plot([x_range[1], x_range[1]], [y_range[0], y_range[1]], z, color=color)
        for x in x_range:
            for y in y_range:
                ax.plot([x, x], [y, y], [z_range[0], z_range[1]], color=color, linestyle='--', alpha=0.6)

    draw_box(ax, x_bounds_mm, y_bounds_mm, z_bounds_mm, color='red')

    # 6. Interactive Logic: Handling the 'Isolate' button
    class ToggleHandler:
        def __init__(self, scatter_obj):
            self.scatter = scatter_obj
            self.is_filtered = False

        def toggle(self, event):
            if not self.is_filtered:
                # Switch to filtered data
                f_idx = np.random.choice(len(filtered_z), min(len(filtered_z), max_points), replace=False)
                self.scatter._offsets3d = (filtered_x[f_idx], filtered_y[f_idx], filtered_z[f_idx])
                self.scatter.set_array(filtered_vals[f_idx])
                btn.label.set_text("Show All Tissue")
            else:
                # Revert to all data
                self.scatter._offsets3d = (all_x_mm[idx], all_y_mm[idx], all_z_mm[idx])
                self.scatter.set_array(all_vals[idx])
                btn.label.set_text("Isolate Urethra")
            self.is_filtered = not self.is_filtered
            plt.draw()

    # UI Elements setup
    ax_button = plt.axes([0.4, 0.05, 0.2, 0.06])
    btn = Button(ax_button, 'Isolate Urethra', color='lightgray', hovercolor='0.9')
    handler = ToggleHandler(scatter)
    btn.on_clicked(handler.toggle)

    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')
    ax.set_title(f'3D Urethra ROI: X{x_bounds_mm}, Y{y_bounds_mm}, Z{z_bounds_mm}')
    # Base the aspect ratio on the volume extent, which also works when the
    # selected threshold produces an empty point cloud.
    physical_extent = np.maximum(np.asarray(iso_volume.shape)[::-1] * target_spacing, 1e-6)
    ax.set_box_aspect(physical_extent)
    if all_vals.size:
        plt.colorbar(scatter, ax=ax, label='Intensity', pad=0.1)
    else:
        ax.text2D(
            0.5,
            0.5,
            f"No candidate voxels above threshold {threshold:g}",
            transform=ax.transAxes,
            ha="center",
        )
    plt.show()
    return fig

def normalize_volume(volume):
    v_min, v_max = np.min(volume), np.max(volume)
    if v_max - v_min > 1e-6:
        norm_vol = (volume - v_min) / (v_max - v_min)
    else:
        norm_vol = volume - v_min
    return norm_vol
