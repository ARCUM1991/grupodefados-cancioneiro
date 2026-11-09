from urllib.parse import urlparse

import yaml


def define_env(env):
    """
    This is the hook for the macros plugin.
    """

    # Load the YAML file
    with open("docs/_data.yaml", "r") as file:
        data = yaml.safe_load(file)

    # When the site is served under a sub-path (e.g. GitHub Pages at
    # /tum-manual-ensaiador/), root-relative paths like /_assets/... must
    # carry that prefix. For the production site the prefix is empty.
    base_path = urlparse(env.conf.get("site_url") or "/").path.rstrip("/")
    for key, value in data.items():
        if isinstance(value, str) and value.startswith("/"):
            data[key] = base_path + value

    # Make the data available as variables in the MkDocs environment
    env.variables.update(data)
