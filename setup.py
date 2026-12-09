from setuptools import find_packages, setup


setup(
    name="erpnext_custom",
    version="0.0.1",
    description="Aplicación personalizada para extender ERPNext",
    packages=find_packages(),
    include_package_data=True,
    zip_safe=False,
)