# Local operations

The launcher uses `~/.sequoia/skill-venv` and stores projects under `~/.sequoia/projects` by default. Set `SEQUOIA_HOME` to a private absolute directory before setup to relocate both. Set `SEQUOIA_DATA` before serving to override only project storage. Use consistent settings across terminals. The source app uses a different default directory. Use one server per library. Stop it before backing up the full project directory. Keep separate originals.

## Optional GPU

CPU mode works without extra setup. For NVIDIA CUDA use a matching driver, CUDA Toolkit, CMake 3.18+ and a supported C++ compiler (on Windows include Visual Studio C++ and CUDA integration). Stop the service first. For a GTX 1650 use `python3.12 scripts/sequoia.py cuda 75` in the installed skill directory. Replace 75 with the target compute capability without the decimal. Restart with `serve`, then run `status`. No GPU binary is shipped. CUDA accelerates grayscale, Laplacian filtering and histogram computation. A startup parity test must pass. Check **CUDA Benchmarks** for fallback details and **Processing** for the actual CUDA count.

## Recover an import

Use trusted JPEG, PNG, TIFF, WebP, DNG, CR2, CR3, NEF or ARW files up to 256 MiB and 110 megapixels. RAW camera support varies with LibRaw. The scanner ignores hidden entries, links and unsupported types. Use **Upload Photos** for individual files or to see rejection reasons. A stalled scan may already have created a project. Check its dashboard before importing missing files and rerun **Processing → Start analysis**. Use the **Failed** filter to investigate analysis failures.

After updating the skill, rerun setup and rebuild any optional CUDA library. Removing the skill folder does not remove data in the default library.
