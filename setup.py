from setuptools import setup, find_packages

setup(
    name="shit",
    version="0.0.1",
    install_requires=["PyYAML", "pytest", "cryptography"],
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    entry_points={
        'console_scripts': [
            'shit=shit.cli:main',
        ],
    }
)
