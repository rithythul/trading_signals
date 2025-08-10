from setuptools import setup, find_packages

with open("requirements.txt") as f:
    requirements = f.read().splitlines()

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="bitriel-trading-signals",
    version="2.0.0",
    author="Bitriel Trading Systems",
    description="Advanced trading signal generation powered by the Bitriel Market Psychology Engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/bitriel/trading-signals",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial :: Investment",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "bitriel-signals=trading_signals.main:main",
            "trading-signals=trading_signals.main:main",
        ],
    },
)