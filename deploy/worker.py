"""Run from the repository root with the Modal CLI after checking workspace limits."""
from pathlib import Path
import modal

root = Path(__file__).resolve().parents[1]
app = modal.App("anisometric-v2")
volume = modal.Volume.from_name("anisometric-models-v2", create_if_missing=False)
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgomp1")
    .pip_install_from_requirements(str(root / "requirements.lock"), extra_options="--no-deps")
    .pip_install_from_requirements(str(root / "inference/local_scientific_api/requirements.lock"), extra_options="--no-deps")
    .pip_install_from_requirements(str(root / "inference/local_crystallography/requirements.lock"), extra_options="--no-deps")
    .env({"PYTHONPATH": "/opt/aniso/inference:/opt/aniso/src:/opt/aniso/secondary",
          "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"})
)
# Allowlist source only. No local datasets, logs, browser files or credentials.
for folder in ["src/bandgap_atlas", "src/anisometric_atlas", "secondary", "inference/atlas_engine", "inference/bandgap_engine", "inference/local_scientific_api", "inference/local_crystallography"]:
    for file in sorted((root / folder).rglob("*.py")):
        if not file.is_symlink() and not any(p.startswith(".") for p in file.relative_to(root).parts):
            image = image.add_local_file(file, "/opt/aniso/" + file.relative_to(root).as_posix())
for name in ["inference/hosted_api.py", "configs/application_candidate_eligibility.json",
             "inference/schemas/v1.0.0.json", "inference/schemas/v2.0.0.json",
             "configs/application_v2.json", "configs/atlas.json", "results/atlas/receipt.json", "inference/reviewer_gateway.py", "inference/hosted_gateway.py"]:
    image = image.add_local_file(root / name, "/opt/aniso/" + name)


@app.function(image=image, volumes={"/models": volume.with_mount_options(read_only=True)},
              secrets=[modal.Secret.from_name("anisometric-site")],
              cpu=(0.5, 1.0), memory=(1024, 1536), min_containers=0, max_containers=1,
              scaledown_window=30, timeout=45, startup_timeout=180,
              block_network=True, restrict_modal_access=True)
@modal.concurrent(max_inputs=4)
@modal.wsgi_app(requires_proxy_auth=True)
def predict():
    import os
    import sys
    sys.path[:0] = ['/opt/aniso/inference', '/opt/aniso/src', '/opt/aniso/secondary']
    from hosted_gateway import authenticated_app, create_gateway
    from hosted_api import hosted, scientific, SCIENCE
    gateway = create_gateway('/models', os.environ['SITE_ORIGIN'])
    return hosted(gateway.origin, SCIENCE, scientific(gateway.service, gateway.atlas), authenticated_app(gateway))


# Only this worker can contact COD. No model mount, no persistent project data.
@app.function(image=image, secrets=[modal.Secret.from_name("anisometric-site")],
              cpu=(0.5, 1.0), memory=(512, 1024), min_containers=0, max_containers=1,
              scaledown_window=45, timeout=65, startup_timeout=180, restrict_modal_access=True)
@modal.concurrent(max_inputs=3)
@modal.wsgi_app(requires_proxy_auth=True)
def specimens():
    import os
    import sys
    sys.path[:0] = ['/opt/aniso/inference', '/opt/aniso/src', '/opt/aniso/secondary']
    from hosted_api import hosted, Workspaces, STRUCTURES
    return hosted(os.environ['SITE_ORIGIN'], STRUCTURES, Workspaces())
