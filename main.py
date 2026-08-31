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

import argparse
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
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
    Compare slice-wise background noise (BN) in a fixed 3D ROI.

    The function uses a paired, two-sided t-test and reports the direction of
    the mean BN change; lower BN is interpreted as better.
    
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
    # Execute a paired, two-sided t-test. For BN, a lower value is better; a
    # significant p-value alone is not sufficient to claim improvement.
    result = utils.paired_ttest_direction(
        sato_bns,
        baseline_bns,
        lower_is_better=True,
    )
    
    print(f"ROI Depth Range: Z[{z1} : {z2}]")
    print(f"Total Slices Analyzed: {len(baseline_bns)}")
    print(f"Mean BN (Baseline): {np.mean(baseline_bns):.4f} ± {np.std(baseline_bns):.4f}")
    print(f"Mean BN (Sato MS):   {np.mean(sato_bns):.4f} ± {np.std(sato_bns):.4f}")

    print(f"Mean Paired Change (Sato - Baseline): {result['mean_change']:.4f}")
    print(f"T-Statistic: {result['t_statistic']:.4f}")
    print(f"P-Value:     {result['p_value']:.6e}") # Using scientific notation for small p-values
    
    print("-" * 60)
    if result["interpretation"] == "improvement":
        print("Conclusion: Statistically significant BN reduction detected (two-sided p < 0.05).")
    elif result["interpretation"] == "worsening":
        print("Conclusion: Statistically significant BN increase detected (two-sided p < 0.05).")
    else:
        print("Conclusion: No statistically significant BN difference detected.")
    print("="*60 + "\n")
    return result

def create_synthetic_trus(shape=(24, 56, 56), spacing=(1.0, 1.0, 1.0), seed=7):
    """Create a small dark tubular phantom for a data-free smoke demo."""
    if len(shape) != 3 or any(size < 8 for size in shape):
        raise ValueError("shape must contain three dimensions of at least 8 voxels")

    rng = np.random.default_rng(seed)
    z, y, x = np.indices(shape, dtype=np.float32)
    center_y = shape[1] * 0.50 + 0.08 * (z - shape[0] / 2)
    center_x = shape[2] * 0.52 - 0.05 * (z - shape[0] / 2)
    radial_distance = np.sqrt((y - center_y) ** 2 + (x - center_x) ** 2)

    # A gently varying background plus speckle-like noise surrounds a dark
    # tube. The positive Hessian branch in the retained method responds to
    # this valley-like structure.
    volume = 0.55 + 0.08 * np.sin(x / 5.0) + 0.05 * np.cos(y / 7.0)
    volume += rng.normal(0.0, 0.035, size=shape)
    volume[radial_distance <= 2.3] -= 0.38
    volume = np.clip(volume, 0.0, 1.0).astype(np.float32)
    return ProstateProject.from_array(volume, spacing=spacing)


def run_synthetic_demo(show=True):
    """Run enhancement on generated data and optionally show an overlay."""
    project = create_synthetic_trus()
    response = project.compute_3d_sato_at_scale(
        project.image,
        sigma_mm=0.7,
        alpha=0.5,
        multi_scale=[0.7, 1.0],
    )
    connectivity = utils.calculate_connectivity_metrics(
        response,
        project.spacing,
        threshold=0.25,
    )
    print("Synthetic demo complete (no medical data used).")
    print(
        "Response range: "
        f"[{response.min():.3f}, {response.max():.3f}], "
        f"components: {connectivity['Frag_Count']}, "
        f"LCR: {connectivity['LCR']:.3f}"
    )

    if show:
        z_index = project.image.shape[0] // 2
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        axes[0].imshow(project.image[z_index], cmap="gray")
        axes[0].set_title("Synthetic input")
        axes[1].imshow(response[z_index], cmap="magma", vmin=0, vmax=1)
        axes[1].set_title("Hessian response")
        axes[2].imshow(project.image[z_index], cmap="gray")
        axes[2].imshow(response[z_index], cmap="jet", alpha=0.45, vmin=0, vmax=1)
        axes[2].set_title("Response overlay")
        for axis in axes:
            axis.axis("off")
        fig.tight_layout()
        plt.show()

    return project, response, connectivity


def run_volume_workflow(input_path, show_gui=True):
    """Run the retained interactive and quantitative workflow on one volume."""
    project = ProstateProject(str(input_path))

    if show_gui:
        visualizer_2d = UrethraVisualizer_2D(project)
        visualizer_2d.show()

    ablation_data = run_ablation_study(project)

    print("\n" + "="*95)
    print(f"{'Experiment Name':<30} | {'CNR':<10} | {'Contrast':<10} | {'BG Noise':<15} | {'LCR':<10}")
    print("-" * 95)
    for name, volume in ablation_data.items():
        metrics = utils.calculate_urethra_3d_metrics(volume, project.spacing)
        normalized = utils.normalize_volume(volume)
        roi_volume = normalized[10:25, 201:251, 211:251]
        connectivity = utils.calculate_connectivity_metrics(
            roi_volume,
            project.spacing,
            threshold=0.4,
        )
        print(
            f"{name:<30} | {metrics['CNR']:<10.4f} | "
            f"{metrics['Contrast']:<10.4f} | "
            f"{metrics['Background_Noise']:<15.4f} | "
            f"{connectivity['LCR']:<10.4f}"
        )
    print("="*95)

    roi_box = ((10, 25), (201, 251), (211, 251))
    perform_statistical_test_roi(ablation_data, project, roi_box)

    if show_gui:
        best_volume = utils.normalize_volume(ablation_data['MultiScale_0.5_1'])
        utils.visualize_features_3d_isotropic(
            best_volume,
            project.spacing,
            threshold=0.4,
        )


def build_argument_parser():
    parser = argparse.ArgumentParser(
        description="Enhance and inspect tube-like candidates in a 3D TRUS volume.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        help=(
            "authorized GIPL/NIfTI volume; defaults to "
            "case001_trus/case001_trus.gipl beside main.py"
        ),
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="run a small synthetic, data-free enhancement example",
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="skip Matplotlib windows (useful for smoke tests and remote hosts)",
    )
    return parser


def main(argv=None):
    args = build_argument_parser().parse_args(argv)
    if args.demo:
        if args.input is not None:
            raise SystemExit("Do not provide an input volume together with --demo.")
        run_synthetic_demo(show=not args.no_gui)
        return 0

    project_dir = Path(__file__).resolve().parent
    input_path = args.input or project_dir / "case001_trus" / "case001_trus.gipl"
    if not input_path.exists():
        raise FileNotFoundError(
            f"Input volume not found: {input_path.resolve()}\n"
            "Pass an authorized volume explicitly, for example:\n"
            "  python main.py /path/to/volume.gipl\n"
            "or run the data-free example:\n"
            "  python main.py --demo"
        )

    run_volume_workflow(input_path, show_gui=not args.no_gui)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())




