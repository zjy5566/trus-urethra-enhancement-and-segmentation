# ==============================================================================
# ACKNOWLEDGEMENT OF GENERATIVE AI USE
# ==============================================================================
# Appendix / Methods Section:
# 
# System Name & Version: Gemini 2.0 Flash (Free Tier)
# Publisher: Google
# URL: https://gemini.google.com/
# Context of Use: 
# Generative AI was utilized to assist in the modularization of the Python 
# architecture, refactoring the Matplotlib-based GUI components, and organizing 
# documentation scripts for the final project submission.
# ==============================================================================

import os
import numpy as np
from scipy import stats
from ProstateProject import ProstateProject
from UrethraVisualizer import UrethraVisualizer_2D
import utils

def run_ablation_study(project):
    """Automates a parameter sweep for the Sato filter and baseline gradient."""
    print("\n--- Starting Ablation Study ---")
    results_3d = {}

    # Exp 1: Baseline
    results_3d['Baseline_Grad'] = project.extract_3d_baseline(sigma_mm=1.0) 

    # Exp 2,3,4,5: Sigma series
    sigmas = [0.25, 0.5, 1, 1.5]
    fixed_alpha = 0.25
    for s in sigmas:
        name = f"Sigma_{s}_Alpha_{fixed_alpha}"
        results_3d[name] = project.compute_3d_sato_at_scale(project.image, sigma_mm=s, alpha=fixed_alpha)

    # Exp 6,7: Alpha series
    alphas = [0.5,1.0]
    fixed_sigma = 0.5
    for a in alphas:
        name = f"Sigma_{fixed_sigma}_Alpha_{a}"
        results_3d[name] = project.compute_3d_sato_at_scale(project.image, sigma_mm=fixed_sigma, alpha=a)

    # Exp 8,9: Multi-scale Fusion
    results_3d["MultiScale_0.25_0.5_1"] = project.compute_3d_sato_at_scale(project.image, sigma_mm=0.25, alpha=1, multi_scale=[0.25, 0.5, 1])
    results_3d["MultiScale_0.5_1"] = project.compute_3d_sato_at_scale(project.image, sigma_mm=0.25, alpha=1, multi_scale=[0.5, 1])
    
    return results_3d

def perform_statistical_test_roi(ablation_data, project, roi_box):
    """
    Performs a paired t-test based on a 3D ROI using the latest ROI Padding algorithm.
    Focuses on Contrast-to-Noise Ratio (CNR) to validate algorithm efficacy.
    
    Args:
        ablation_data: Dictionary containing processed volumes (Baseline and Sato).
        project: ProstateProject instance for metadata and spacing.
        roi_box: ROI indices in the format ((z_min, z_max), (y_min, y_max), (x_min, x_max)).
    """
    print("\n" + "="*60)
    print("--- Statistical Significance Testing (ROI Padding Method) ---")
    
    # Extract comparison groups
    baseline = ablation_data['Baseline_Grad']
    best_sato = ablation_data['MultiScale_0.5_1']
    
    # 1. Parse ROI boundaries
    (z1, z2), (y1, y2), (x1, x2) = roi_box
    
    # Define the 2D Target box [y1, y2, x1, x2] for slice-wise calculation
    target_roi_box_2d = [y1, y2, x1, x2]
    
    z_slices = np.arange(z1, z2)
    
    baseline_cnrs = []
    baseline_bns = []
    sato_cnrs = []
    sato_bns = []
    # 2. Slice-wise Metric Extraction
    for z in z_slices:
        if z >= project.image.shape[0]: 
            break
        
        slice_b = baseline[z, :, :]
        slice_s = best_sato[z, :, :]

        # Calculate BN using the ROI Padding algorithm (bg_padding=50)
        cnr_b, bn_b = utils.calculate_slice_metric_roi(slice_b, target_roi_box_2d, bg_padding=50)
        cnr_s, bn_s = utils.calculate_slice_metric_roi(slice_s, target_roi_box_2d, bg_padding=50)
        
        # 3. Valid Data Filtering (Ensure pairs exist for the same slice)
        if np.isfinite(cnr_b) and np.isfinite(cnr_s):
            baseline_cnrs.append(cnr_b)
            sato_cnrs.append(cnr_s)
        if np.isfinite(bn_b) and np.isfinite(bn_s):
            baseline_bns.append(bn_b)
            sato_bns.append(bn_s)

    # 4. Statistical Evaluation
    if len(baseline_bns) < 5:
        print(f"Error: Insufficient valid slices ({len(baseline_bns)}). T-test aborted.")
        return
    # Execute Paired T-Test
    # H0: There is no significant difference in BN between groups.
    t_stat, p_value = stats.ttest_rel(sato_bns, baseline_bns)
    
    print(f"ROI Depth Range: Z[{z1} : {z2}]")
    print(f"Total Slices Analyzed: {len(baseline_bns)}")
    print(f"Mean BN (Baseline): {np.mean(baseline_bns):.4f} ± {np.std(baseline_bns):.4f}")
    print(f"Mean BN (Sato MS):   {np.mean(sato_bns):.4f} ± {np.std(sato_bns):.4f}")

    print(f"T-Statistic: {t_stat:.4f}")
    print(f"P-Value:     {p_value:.6e}") # Using scientific notation for small p-values
    
    print("-" * 60)
    if p_value < 0.05:
        print("Conclusion: Statistically SIGNIFICANT improvement detected (p < 0.05).")
    else:
        print("Conclusion: No significant difference. Consider refining ROI localization.")
    print("="*60 + "\n")

if __name__ == "__main__":
    # Resolve the input relative to this script so execution is independent of
    # the current working directory and works on Windows, macOS, and Linux.
    project_dir = os.path.dirname(os.path.abspath(__file__))
    FILE = os.path.join(project_dir, "case001_trus", "case001_trus.gipl")

    if not os.path.exists(FILE):
        raise FileNotFoundError(
            f"Input volume not found: {FILE}\n"
            "Place an authorized GIPL volume at "
            "'case001_trus/case001_trus.gipl'."
        )
    else:
        proj = ProstateProject(FILE)

        # 1. Start 2D Interactive Tool
        Visualizer_2D = UrethraVisualizer_2D(proj)
        Visualizer_2D.show()

        # 2. Perform Ablation Study
        ablation_data = run_ablation_study(proj)

        # 3. Summary Table Generation (Existing logic)
        print("\n" + "="*95)
        print(f"{'Experiment Name':<30} | {'CNR':<10} | {'Contrast':<10} | {'BG Noise':<15} | {'LCR':<10}")
        print("-" * 95)
        for name, vol in ablation_data.items():
            m = utils.calculate_urethra_3d_metrics(vol, proj.spacing)
            vol_n = utils.normalize_volume(vol)
            roi_vol = vol_n[10:25, 201:251, 211:251] 
            conn = utils.calculate_connectivity_metrics(roi_vol, proj.spacing, threshold=0.4)
            print(f"{name:<30} | {m['CNR']:<10.4f} | {m['Contrast']:<10.4f} | {m['Background_Noise']:<15.4f} | {conn['LCR']:<10.4f}")
        print("="*95)

        # 4.Statistical Testing
        roi_box = ((10, 25), (201, 251), (211, 251))  # Define the ROI box as used in summary table
        perform_statistical_test_roi(ablation_data, proj, roi_box)
        # 5. Visualize Best Result in 3D
        best_exp_name = 'MultiScale_0.5_1'         
        best_vol = utils.normalize_volume(ablation_data[best_exp_name])
        utils.visualize_features_3d_isotropic(best_vol, proj.spacing, threshold=0.4)




