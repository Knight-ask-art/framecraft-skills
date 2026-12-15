# Research basis and deployment limits

Checked on 2026-12-14. Sources support the stated components, not an independently validated universal line-art system. No third-party model weights are bundled or silently downloaded.

| Primary source | Relevant fact | Decision in this skill |
|---|---|---|
| [RINDNet, ICCV 2021](https://openaccess.thecvf.com/content/ICCV2021/papers/Pu_RINDNet_Edge_Detection_for_Discontinuity_in_Reflectance_Illumination_Normal_and_ICCV_2021_paper.pdf) | Distinguishes reflectance, illumination, normal and depth discontinuities | Ask why a line exists; a generic edge detector is not sufficient |
| [Suggestive Contours, SIGGRAPH 2003](https://gfx.cs.princeton.edu/pubs/DeCarlo_2003_SCF/index.php) | Selected interior contours can communicate shape beyond silhouette alone | Preserve form information; do not reduce everything to an outline |
| [Blender FreestyleLineSet API](https://docs.blender.org/api/4.2/bpy.types.FreestyleLineSet.html) | Exposes visible/hidden selection and distinct silhouette, crease, material and marked-edge types | When true geometry exists, select useful visible edges rather than all mesh edges |
| [ControlNet 1.1 official repository](https://github.com/lllyasviel/ControlNet-v1-1-nightly) | Different controls expect different preprocessing; Normal BAE follows a particular normal convention | Verify actual conditioning adapter and encoding before submission |
| [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) | Default models estimate relative depth; metric models are separate. Small weights are Apache-2.0; Base/Large/Giant are CC-BY-NC-4.0 | Record exact checkpoint and depth meaning; do not assert metric geometry or universal commercial suitability |
| [SAM 2](https://github.com/facebookresearch/sam2) | Promptable image/video segmentation; checkpoints and primary code are Apache-2.0 | Use reviewed region masks, not automatic material or physical-edge truth |
| [TEED](https://github.com/xavysp/TEED) | Lightweight edge detector; repository MIT license | Optional proposal source, not a finished drawing or lighting classifier |
| [Bae surface-normal uncertainty](https://github.com/baegwangbin/surface_normal_uncertainty) | Normal estimation with uncertainty; MIT implementation. Official guidance distinguishes NYUv2 center-crop limitations and ScanNet use for own images | Track checkpoint, valid region, uncertainty and domain; do not treat outdoor predictions as exact |

The three-layer route, conservative map validation, visual acceptance rules, and stop rule are this skill's engineering synthesis. The sources do not prove that combining all models yields better art. The local multi-image source-plus-guide route uses actual supported image attachments; it is not typed ControlNet conditioning.

The prior [V2.1 research report](https://chatgpt.com/library?file_id=libfile_54013b5d36ac8191b1cc32ae2f1b21b0&account_id=c6c85289-5995-41a6-98fe-46e1246d54ac) supplied the architecture proposal. The present implementation was built from the retrieved RC7 archive and that report. Report-linked temporary candidate files were not available in this workspace or returned as a durable package in the filename search; no claim is made that their exact code or experiment was recovered.

Do not interpret a model-family license as permission for every checkpoint, dataset, hosted endpoint, or downstream dependency. When choosing an external production stack, record the exact provider and version and check its current terms. The built-in image route does not require installing these research models.
