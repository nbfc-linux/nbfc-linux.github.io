#!/usr/bin/env python3

import os
import sys
import json
import requests

os.chdir(os.path.dirname(os.path.abspath(__file__)))

CORE_DISTRIBUTIONS = ['ARCH', 'DEBIAN_BOOKWORM', 'DEBIAN_TRIXIE', 'UBUNTU_JAMMY', 'UBUNTU_NOBLE', 'UBUNTU_RESOLUTE', 'LINUX_MINT_21', 'LINUX_MINT_22', 'FEDORA_43', 'FEDORA_44', 'FEDORA_45', 'OPENSUSE']
GUI_DISTRIBUTIONS = ['ARCH', 'DEBIAN', 'FEDORA', 'OPENSUSE']
TRAY_DISTRIBUTIONS = ['ARCH', 'DEBIAN_BOOKWORM', 'DEBIAN_TRIXIE', 'UBUNTU_JAMMY', 'UBUNTU_NOBLE', 'UBUNTU_RESOLUTE', 'LINUX_MINT_21', 'LINUX_MINT_22', 'FEDORA_43', 'FEDORA_44', 'FEDORA_45', 'OPENSUSE']

class GitHubAsset:
    def __init__(self, data):
        self.name = data['name']
        self.size = str(int(data['size'] / 1024))
        self.url  = data['browser_download_url']

class GitHubLatestReleasesQuery:
    def __init__(self, owner, repo):
        url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        self.tag = data['tag_name']
        self.assets = [GitHubAsset(i) for i in data['assets']]

def replace_asset_data(content, owner, repo, placeholder, distributions):
    releases = GitHubLatestReleasesQuery(owner, repo)
    assets = {}

    for asset in releases.assets:
        for key in distributions:
            if asset.name.startswith(key.lower().replace('_', '-')):
                assets[key] = asset
                break
        else:
            raise RuntimeError(f"{repo}: no distribution matches asset {asset.name!r}")

    missing = [k for k in distributions if k not in assets]
    if missing:
        raise RuntimeError(f"{repo}: missing assets for {', '.join(missing)}")

    content = content.replace(f'%{placeholder}_TAG%', releases.tag)

    for key, asset in assets.items():
        content = content.replace(f'%{placeholder}_{key}_PACKAGE%', asset.name)
        content = content.replace(f'%{placeholder}_{key}_URL%',     asset.url)
        content = content.replace(f'%{placeholder}_{key}_KB%',      asset.size)

    return content

def make_index_html():
    with open('index.in.html', 'r', encoding='UTF-8') as fh:
        content = fh.read()

    content = replace_asset_data(content, 'nbfc-linux', 'nbfc-linux', 'NBFC_LINUX', CORE_DISTRIBUTIONS)
    content = replace_asset_data(content, 'nbfc-linux', 'nbfc-gtk',   'NBFC_GTK', GUI_DISTRIBUTIONS)
    content = replace_asset_data(content, 'nbfc-linux', 'nbfc-qt',    'NBFC_QT', GUI_DISTRIBUTIONS)
    content = replace_asset_data(content, 'nbfc-linux', 'nbfc-xfce4-tray', 'NBFC_XFCE4_TRAY', TRAY_DISTRIBUTIONS)

    with open('index.html', 'w', encoding='UTF-8') as fh:
        fh.write(content)

def make_config_data_js():
    config_data = []

    url = 'https://api.github.com/repos/nbfc-linux/configs/contents/1.0/configs';
    response = requests.get(url)
    response.raise_for_status()
    files = response.json()
    for file in files:
        config_data.append(file['name'].replace('.json', ''))

    url = 'https://raw.githubusercontent.com/nbfc-linux/configs/refs/heads/main/1.0/model_support.json'
    response = requests.get(url)
    response.raise_for_status()
    model_database = response.json()
    for model in model_database.keys():
        if model == "Input Model Name":
            continue
        config_data.append(model)

    with open('configs/data.js', 'w', encoding='UTF-8') as fh:
        fh.write('const configs = ')
        json.dump(config_data, fh, indent=1)
        fh.write(';')

make_index_html()
make_config_data_js()
