import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, Slider

class UrethraVisualizer_2D:
    """
    An interactive Multi-Planar Reconstruction (MPR) viewer for 3D medical volumes.
    
    Features:
    - Orthogonal Views: Axial, Coronal, and Sagittal slice synchronization.
    - Oblique Reslicing: Real-time 2D plane extraction based on a rotatable normal vector.
    - Feature Overlay: Semi-transparent 'jet' colormap overlay for Sato Tubeness maps.
    - Crosshair Sync: Click-to-center functionality across all orthogonal views.
    """
    def __init__(self, processor_instance):
        """
        Initializes the 2x2 subplot layout and interactive widgets.
        
        Logic:
        - Subplots [0,0], [0,1], and [1,0] represent the standard orthogonal planes.
        - Subplot [1,1] is reserved for the dynamically computed Oblique Reslice.
        - Slider & Button: Integrated for slope adjustment and triggering the Sato Filter.
        """
        self.image = processor_instance.image
        self.processor = processor_instance 
        self.shape = processor_instance.image.shape
        self.feature_map = None
        self.show_feature = False
        preferred_indices = np.array([15, 235, 234])
        preferred_center = np.array([19, 236, 234])
        upper_bounds = np.asarray(self.shape) - 1
        self.indices = np.clip(preferred_indices, 0, upper_bounds)
        self.center_point = np.clip(preferred_center, 0, upper_bounds)
        self.slope = 0.0
        self.normal_vector = np.array([-0.79903692,  0.60128196,  0.]) # Initial normal
        
        self.fig, self.axs = plt.subplots(2, 2, figsize=(12, 10))
        self.fig.canvas.manager.set_window_title('3D Visualization Tool')
        
        # UI Setup: Standard Anatomical Viewports
        self.axs[0, 0].set_title('Axial View')
        self.axs[0, 1].set_title('Coronal View')
        self.axs[1, 0].set_title('Sagittal View')
        self.axs[1, 1].set_title('Oblique Reslice')
        
        # Initialize Image Displays
        self.im_ax = self.axs[0, 0].imshow(self.image[self.indices[0], :, :], cmap='gray', aspect='auto')
        self.im_cor = self.axs[0, 1].imshow(self.image[:, self.indices[1], :], cmap='gray', aspect='auto')
        self.im_sag = self.axs[1, 0].imshow(self.image[:, :, self.indices[2]], cmap='gray', aspect='auto')
        self.im_res = self.axs[1, 1].imshow(np.zeros((100, 100)), cmap='gray', aspect='auto')

        # Feature Overlay setup (initially transparent)
        overlay_kwargs = {'cmap': 'jet', 'alpha': 0.0, 'aspect': 'auto'}
        self.feat_ax = self.axs[0, 0].imshow(np.zeros(self.shape[1:]), **overlay_kwargs)
        self.feat_cor = self.axs[0, 1].imshow(np.zeros((self.shape[0], self.shape[2])), **overlay_kwargs)
        self.feat_sag = self.axs[1, 0].imshow(np.zeros((self.shape[0], self.shape[1])), **overlay_kwargs)
        self.feat_res = self.axs[1, 1].imshow(np.zeros((100, 100)), **overlay_kwargs)
        
        # Widget Placement
        ax_slope = plt.axes([0.15, 0.02, 0.45, 0.03])
        self.slope_slider = Slider(ax_slope, 'Slope', -1.5, 1.5, valinit=0.0)
        ax_button = plt.axes([0.7, 0.02, 0.15, 0.04])
        self.btn_feature = Button(ax_button, 'Extract Feature', color='lightgoldenrodyellow')
        self.btn_feature.on_clicked(self._on_extract_feature)
        
        # Event Callbacks
        self.fig.canvas.mpl_connect('scroll_event', self._on_scroll)
        self.fig.canvas.mpl_connect('button_press_event', self._on_click)
        self.slope_slider.on_changed(self._update_reslice)
        
        self._draw_lines() # Draw the initial reslice indicator line
        self.fig.subplots_adjust(left=0.08, bottom=0.15, right=0.95, top=0.92, wspace=0.2, hspace=0.3)

    def _on_extract_feature(self, event):
        """Computes the Sato Tubeness map and toggles the visible overlay."""
        print("Extracting Sato features...")
        self.feature_map = self.processor.compute_3d_sato_at_scale(self.image, sigma_mm=0.5, alpha=0.25, multi_scale=[0.5, 1.0])
        self.show_feature = True
        self._update_display()
        self._update_reslice()

    def _update_display(self):
        """Updates the 2D pixel data for the three orthogonal viewports."""
        z, y, x = self.indices
        self.im_ax.set_data(self.image[z, :, :])
        self.im_cor.set_data(self.image[:, y, :])
        self.im_sag.set_data(self.image[:, :, x])
        
        if self.show_feature and self.feature_map is not None:
            self.feat_ax.set_data(self.feature_map[z, :, :])
            self.feat_cor.set_data(self.feature_map[:, y, :])
            self.feat_sag.set_data(self.feature_map[:, :, x])
            for feat_im in [self.feat_ax, self.feat_cor, self.feat_sag]:
                feat_im.set_alpha(0.4) # Make feature map semi-transparent
                feat_im.set_clim(self.feature_map.min(), self.feature_map.max())
        self.fig.canvas.draw_idle()

    def _draw_lines(self):
        """Draws the red indicator line in the Sagittal view to show the reslice plane orientation."""
        while self.axs[1, 0].lines: self.axs[1, 0].lines[0].remove()
        y_c, z_c = self.center_point[1], self.center_point[0]
        y_vals = np.array([0, self.shape[1]]) 
        z_vals = self.slope * (y_vals - y_c) + z_c # Linear equation for the plane edge
        self.axs[1, 0].plot(y_vals, z_vals, 'r-', lw=1.5)
        
        # Update the 3D normal vector based on the 2D slope
        self.normal_vector = np.array([-self.slope, 1.0, 0])
        self.normal_vector /= (np.linalg.norm(self.normal_vector) + 1e-8)
        self.axs[1, 0].set_xlim(0, self.shape[1])
        self.axs[1, 0].set_ylim(self.shape[0], 0)
    
    def _update_reslice(self, val=None):
        """Triggers the Oblique Reslicing algorithm and updates the 4th viewport."""
        if val is not None: self.slope = val
        self._draw_lines()
        res_img = self.processor.reslice_image(self.image, self.center_point, self.normal_vector)
        if res_img is not None and res_img.size > 0:
            self.im_res.set_data(res_img.T)
            self.im_res.set_clim(res_img.min(), res_img.max())
            if self.show_feature and self.feature_map is not None:
                res_feat = self.processor.reslice_image(self.feature_map, self.center_point, self.normal_vector)
                self.feat_res.set_data(res_feat.T)
                self.feat_res.set_alpha(0.5)
                self.feat_res.set_clim(self.feature_map.min(), self.feature_map.max())
                w, h = res_feat.shape
            else:
                w, h = res_img.shape
            # Ensure the aspect ratio and bounds match the resliced data
            self.im_res.set_extent([0, w, h, 0])
            self.feat_res.set_extent([0, w, h, 0])
            self.axs[1, 1].set_xlim(0, w)
            self.axs[1, 1].set_ylim(h, 0)
            self.axs[1, 1].set_aspect('auto')
            self.fig.canvas.draw_idle()

    def _on_click(self, event):
        """Handles cross-viewport synchronization by clicking to select a new 3D center."""
        if event.inaxes is None or event.inaxes == self.axs[1, 1]:
            return

        if event.xdata is None or event.ydata is None:
            return
        ix, iy = int(event.xdata), int(event.ydata)
        
        # Logic: Map 2D click coordinates back to 3D volume indices
        if event.inaxes == self.axs[0, 0]:      # Axial (X-Y) click updates X and Y
            self.center_point[2] = ix 
            self.center_point[1] = iy 
            self.center_point[0] = self.indices[0] 

        elif event.inaxes == self.axs[0, 1]:    # Coronal (X-Z) click updates X and Z
            self.center_point[2] = ix 
            self.center_point[0] = iy 
            self.center_point[1] = self.indices[1]

        elif event.inaxes == self.axs[1, 0]:    # Sagittal (Y-Z) click updates Y and Z
            self.center_point[1] = ix 
            self.center_point[0] = iy 
            self.center_point[2] = self.indices[2]

        self.center_point = np.clip(self.center_point, 0, np.asarray(self.shape) - 1)
        self.indices = self.center_point.copy()
        print(f"Syncing Center to: Z={self.indices[0]}, Y={self.indices[1]}, X={self.indices[2]}")
        self._update_display()
        self._update_reslice()

    def _on_scroll(self, event):
        """Enables mouse-wheel scrolling to navigate through slices in any viewport."""
        ax_map = {self.axs[0,0]: 0, self.axs[0,1]: 1, self.axs[1,0]: 2}
        if event.inaxes in ax_map:
            idx = ax_map[event.inaxes]
            step = 1 if event.button == 'up' else -1
            self.indices[idx] = np.clip(self.indices[idx] + step, 0, self.shape[idx]-1)
            self._update_display()
        
    def show(self):
        """Displays the GUI and returns final user parameters after closing."""
        plt.show()
        return self.center_point, self.normal_vector
