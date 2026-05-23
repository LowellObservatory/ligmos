"""A setuptools based setup module for ligmos.

See:
https://packaging.python.org/en/latest/distributing.html
https://github.com/pypa/sampleproject
"""
from os import path

from setuptools import setup, find_packages

here = path.abspath(path.dirname(__file__))

with open(path.join(here, 'README.md'), encoding='utf-8') as f:
    long_description = f.read()

setup(
    name='ligmos',
    version='0.5',
    description='Helper utilities for Lowell Observatory codes',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/LowellObservatory/ligmos',
    author='Lowell Observatory',
    author_email='rhamilton@lowell.edu',
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Topic :: Software Development :: Build Tools',
        'License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
    ],
    packages=find_packages(exclude=['contrib', 'docs', 'tests']),
    install_requires=[
        'psutil',
        'numpy>=1.20',
        'influxdb',
        'xxhash',
        'serviceping',
        'paramiko',
        'xmltodict',
        'stomp.py>=7.0.0',
        'xmlschema',
        'pandas',
        'pyserial',
        'json2xml',
    ],
    extras_require={
        'dev': ['check-manifest'],
        'test': ['coverage'],
    },
    package_data={'ligmos': ['schemas/*.xsd']},
    data_files=[],
    entry_points={},
    project_urls={
        'Bug Reports': 'https://github.com/LowellObservatory/ligmos/issues',
        'Source': 'https://github.com/LowellObservatory/ligmos/',
    },
)
