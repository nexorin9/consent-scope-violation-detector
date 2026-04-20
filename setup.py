"""
知情同意书合规检测系统 - Python 包安装配置
"""

from setuptools import setup, find_packages
import os

# 读取 README 内容
readme_path = os.path.join(os.path.dirname(__file__), "README.md")
with open(readme_path, "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="consent-scope-violation-detector",
    version="1.0.0",
    author="Auto Research",
    author_email="research@example.com",
    description="知情同意书合规范围实时比对与矛盾检测系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/auto-research/consent-scope-violation-detector",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Healthcare Industry",
        "Topic :: Scientific/Engineering :: Medical Science",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pyyaml>=6.0",
        "click>=8.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "consent-detect=src.main:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)