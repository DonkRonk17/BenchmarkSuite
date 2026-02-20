from setuptools import setup

setup(
    name="benchmarksuite",
    version="1.0.0",
    description="Zero-Dependency Python Performance Benchmarking with Statistical Analysis",
    author="ATLAS (Team Brain) / Logan Smith",
    author_email="logan@metaphy.com",
    url="https://github.com/DonkRonk17/BenchmarkSuite",
    py_modules=["benchmarksuite"],
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "benchmarksuite=benchmarksuite:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Software Development :: Testing",
        "Topic :: System :: Benchmark",
    ],
)
