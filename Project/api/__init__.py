# Import pandas before torch/qdrant native extensions. On this Windows build,
# initialising pyarrow after those DLLs can access-violate during module load.
import pandas as _pandas  # noqa: F401
