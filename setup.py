# Copyright (c) Meta Platforms, Inc.
# All rights reserved.

from pathlib import Path
import os
from setuptools import setup, find_packages
from torch.utils.cpp_extension import BuildExtension, CUDAExtension

# ---- Force-inject flags (fixes CUDA 12.1 vs MSVC minor mismatch on Windows) ----
class BuildExtForceFlag(BuildExtension):
    def build_extensions(self):
        for ext in self.extensions:
            ext.extra_compile_args = getattr(ext, "extra_compile_args", {}) or {}
            nvcc_flags = list(ext.extra_compile_args.get("nvcc", []))
            cxx_flags = list(ext.extra_compile_args.get("cxx", []))

            # merge env flags if present
            env_flags = os.environ.get("TORCH_NVCC_FLAGS", "")
            if env_flags.strip():
                for tok in env_flags.split():
                    if tok not in nvcc_flags:
                        nvcc_flags.append(tok)

            # allow newer MSVC
            if "-allow-unsupported-compiler" not in nvcc_flags:
                nvcc_flags.append("-allow-unsupported-compiler")

            if "-O3" not in nvcc_flags:
                nvcc_flags.append("-O3")
            if "/MD" not in cxx_flags:
                cxx_flags.append("/MD")

            ext.extra_compile_args["nvcc"] = nvcc_flags
            ext.extra_compile_args["cxx"] = cxx_flags
        super().build_extensions()
# -----------------------------------------------------------------------------

NAME = "SAM 2"
VERSION = "1.0"
DESCRIPTION = "SAM 2: Segment Anything in Images and Videos"
URL = "https://github.com/facebookresearch/segment-anything-2"
AUTHOR = "Meta AI"
AUTHOR_EMAIL = "segment-anything@meta.com"
LICENSE = "Apache-2.0"

# README (UTF-8)
readme = Path(__file__).with_name("README.md")
LONG_DESCRIPTION = readme.read_text(encoding="utf-8") if readme.exists() else DESCRIPTION

# sources (존재하는 파일만 사용)
sources = [
    "sam2/csrc/connected_components.cu",
]
cpu_cpp = Path("sam2/csrc/connected_components_cpu.cpp")
if cpu_cpp.exists():
    sources.append(str(cpu_cpp))  # 있으면 포함, 없으면 생략

nvcc_base = [
    "-DCUDA_HAS_FP16=1",
    "-D__CUDA_NO_HALF_OPERATORS__",
    "-D__CUDA_NO_HALF_CONVERSIONS__",
    "-D__CUDA_NO_HALF2_OPERATORS__",
]
cxx_base = ["/MD"]

ext_modules = [
    CUDAExtension(
        name="sam2._C",
        sources=sources,
        extra_compile_args={"cxx": cxx_base, "nvcc": nvcc_base},
    )
]

REQUIRED_PACKAGES = [
    "torch>=2.3.1",
    "torchvision>=0.18.1",
    "numpy>=1.24.4",
    "tqdm>=4.66.1",
    "hydra-core>=1.3.2",
    "iopath>=0.1.10",
    "pillow>=9.4.0",
]

EXTRA_PACKAGES = {
    "demo": ["matplotlib>=3.9.1", "jupyter>=1.0.0", "opencv-python>=4.7.0"],
    "dev": ["black==24.2.0", "usort==1.0.2", "ufmt==2.0.0b2"],
}

setup(
    name=NAME,
    version=VERSION,
    description=DESCRIPTION,
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    url=URL,
    author=AUTHOR,
    author_email=AUTHOR_EMAIL,
    license=LICENSE,
    packages=find_packages(exclude=("notebooks",)),
    install_requires=REQUIRED_PACKAGES,
    extras_require=EXTRA_PACKAGES,
    python_requires=">=3.10",
    ext_modules=ext_modules,
    cmdclass={"build_ext": BuildExtForceFlag},
)
