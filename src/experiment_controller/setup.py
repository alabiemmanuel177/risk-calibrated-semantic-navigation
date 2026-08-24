from setuptools import find_packages, setup
from glob import glob

package_name = "experiment_controller"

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
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Emmanuel Alabi Olasubomi",
    maintainer_email="alabiemmanuel177@gmail.com",
    description="Episode orchestration, manifest execution and deterministic resets.",
    license="MIT",
    entry_points={"console_scripts": [
        "preflight = experiment_controller.preflight:main",
        "run_episode = experiment_controller.run_episode:main",
        "run_campaign = experiment_controller.run_campaign:main",
    ]},
)
