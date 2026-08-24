from setuptools import find_packages, setup
from glob import glob

package_name = "uncertainty_estimation"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools", "numpy", "scipy"],
    zip_safe=True,
    maintainer="Emmanuel Alabi Olasubomi",
    maintainer_email="alabiemmanuel177@gmail.com",
    description="Temperature scaling, deep ensembles and MC dropout estimators.",
    license="MIT",
    entry_points={"console_scripts": []},
)
