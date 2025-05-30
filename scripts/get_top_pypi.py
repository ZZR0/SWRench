import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.exceptions import RequestException

os.environ["LIBRARIES_API_KEY"] = "your_libraries_api_key"

from pybraries.search import Search
from tqdm import tqdm
from github import Github
from github import Auth
from urllib.parse import urlparse


def get_top_PyPI_package(repo_num=1000, repo_size=100000):
    search = Search()
    auth = Auth.Token("your_github_token")
    g = Github(auth=auth)
    package_list = []
    if repo_num % 100 == 0:
        pagenum = repo_num // 100 + 1
    else:
        pagenum = repo_num // 100 + 2

    for page in tqdm(range(1, pagenum)):
        retries = 3  # 最大重试次数
        retry_delay = 5  # 重试间隔（秒）

        for attempt in range(retries):
            try:
                info = search.project_search(
                    keywords="",
                    languages="Python",
                    sort="rank",
                    platform="pypi",
                    page=page,
                    per_page=min(100, repo_num - 100 * (page - 1)),
                )
                package_list += info
                print(f"package_list: {len(package_list)} (page {page}/{pagenum-1})")
                break  # 成功获取数据，跳出重试循环

            except (RequestException, Exception) as e:
                if attempt < retries - 1:  # 如果不是最后一次尝试
                    print(
                        f"Error fetching page {page}: {str(e)}. Retrying in {retry_delay}s... (attempt {attempt+1}/{retries})"
                    )
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避策略
                else:
                    print(
                        f"Failed to fetch page {page} after {retries} attempts: {str(e)}"
                    )

    url_list = []
    repo_list = []
    for item in tqdm(package_list):
        # 有些包没有github链接
        if item["repository_url"] is None:
            continue
        if item["repository_url"].find("github") == -1:
            continue
        # 处理github链接
        repo_url = item["repository_url"].rstrip("/")
        if item["repository_url"].endswith(".git"):
            item["repository_url"] = item["repository_url"][:-4]
        # 解析出github仓库的owner/repo
        parsed_url = urlparse(item["repository_url"])
        path_parts = parsed_url.path.strip("/").split("/")
        if len(path_parts) == 2:
            item["name"] = path_parts[0] + "/" + path_parts[1]
        else:
            continue
        # 去重
        duplication = False
        for repo in repo_list:
            if item["repository_url"] == repo["repository_url"]:
                duplication = True
                break
        if not duplication:
            repo_list.append(item)

    exclude_repo = [
        "astropy/astropy",
        "django/django",
        "matplotlib/matplotlib",
        "mwaskom/seaborn",
        "pallets/flask",
        "psf/requests",
        "pydata/xarray",
        "pylint-dev/pylint",
        "pytest-dev/pytest",
        "scikit-learn/scikit-learn",
        "sphinx-doc/sphinx",
        "sympy/sympy",
    ]
    new_repo_list = []
    for pkg in tqdm(repo_list):
        if pkg["name"] in exclude_repo:
            continue
        repo = g.get_repo(pkg["name"])
        try:
            max_pr_count = repo.get_pulls(sort="created", direction="desc")[0].number
        except Exception as e:
            print(f"Error getting {pkg['name']}: {str(e)}")
            continue
        new_repo_list.append({
            "repo_name": pkg["name"],
            "url": pkg["repository_url"],
            "description": pkg["description"],
            "stars": pkg["stars"],
            "forks": pkg["forks"],
            "max_pr_count": max_pr_count,
            "language": pkg["language"].lower(),
        })
    print(f"repo_list count: {len(new_repo_list)}")
    return new_repo_list


if __name__ == "__main__":
    list = get_top_PyPI_package(repo_num=200, repo_size=100000)
    with open("top_pypi.json", "w") as f:
        json.dump(list, f, indent=4)

