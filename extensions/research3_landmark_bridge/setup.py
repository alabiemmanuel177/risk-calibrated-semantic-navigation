from setuptools import find_packages, setup

package_name = "research3_landmark_bridge"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools", "numpy", "scipy", "pyyaml"],
    tests_require=["pytest"],
    test_suite="test",
    zip_safe=True,
    maintainer="Emmanuel Alabi Olasubomi",
    maintainer_email="alabiemmanuel177@gmail.com",
    description="Opt-in RGB-D landmark instance producer for Research 3.",
    license="MIT",
    entry_points={
        "console_scripts": [
            "landmark_observation_node = research3_landmark_bridge.node:main",
        ],
    },
)
