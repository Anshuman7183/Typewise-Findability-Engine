# Launch

**All six launch steps were done on 29 December 2026.** Online are [the website](https://anshuman7183.github.io/sifarish/), the [live checker](CHECKER.md) on Render and the [Typewise dashboard](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/). The steps are kept below as a record. We launched before the fix test had a result. That result is added later, as an update.

Nothing is merged or published until the owner says so.

## How to update the site

1. On the `sifarish` branch, build the data files and check everything:

```powershell
cd "d:\projects\Typewise Findability Engine"
.venv\Scripts\python -m sifarish.build_site --run 2026-W52-main
.venv\Scripts\python -m sifarish.validate
.venv\Scripts\python -m sifarish.build_site --check
.venv\Scripts\python -m pytest
```

2. Commit, push `sifarish`, and merge it into `main` with a pull request and **Create a merge commit**. GitHub runs all tests by itself.
3. Publish: on GitHub, **Actions > Publish the site > Run workflow**, branch `main`. This never runs by itself, and it is needed only if a file in `site/` changed.
4. Open the website and look at what changed.

After every change on `main`, Render starts the live checker again and Streamlit updates the dashboard, both by themselves.

## How to undo

| What | How |
| --- | --- |
| A bad update | press **Revert** on the merged pull request, merge the revert, and publish again. To bring the work back later, first revert the revert |
| The website | **Settings > Pages**, open the menu next to "Your site is live", choose **Unpublish site**. Search engines may keep a copy |
| The live checker | on Render, open the service, then **Settings**, and suspend or delete it. Delete its key on Groq. The website then says that the checker is not available, and the rest still works |
| The dashboard | on [share.streamlit.io](https://share.streamlit.io), delete the app. The code stays on GitHub |
| The new repository name | delete the dashboard first, rename the repository back, then do steps 2 and 6 again with the old name |

## The six steps, as a record

| Step | Where | Who |
| --- | --- | --- |
| [1. Delete the Streamlit app](#1-delete-the-streamlit-app) | Streamlit | you |
| [2. Rename the repository](#2-rename-the-repository) | GitHub, then this computer | you, then Claude Code |
| [3. Set the Pages source](#3-set-the-pages-source) | GitHub | you |
| [4. Merge and publish](#4-merge-and-publish) | GitHub | you |
| [5. Start the live checker on Render](#5-start-the-live-checker-on-render) | Render | you, because you paste the key |
| [6. Put the Streamlit app back](#6-put-the-streamlit-app-back) | Streamlit | you |

The Typewise dashboard was offline from step 1 to step 6. It kept its old address, so old links work.

**Before you start**, on the `sifarish` branch, with everything committed and pushed:

```powershell
cd "d:\projects\Typewise Findability Engine"
git status
.venv\Scripts\python -m sifarish.validate
.venv\Scripts\python -m sifarish.build_site --check
```

### 1. Delete the Streamlit app

Streamlit finds an app by its repository name. [Its guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/rename-your-app) says to delete the app **before** a rename, or you can lose control of it.

1. On [share.streamlit.io](https://share.streamlit.io), open the app's **Settings**. Write down its address, its Python version and any secrets.
2. Delete the app. This removes only the running copy. The code stays on GitHub.

- **What it breaks:** the [dashboard](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/) is offline until step 6.
- **Undo:** create the app again as in step 6, with the old repository name.

### 2. Rename the repository

1. On GitHub: **Settings > General > Repository name**, type `sifarish`, press **Rename**.
2. On your computer:

```powershell
cd "d:\projects\Typewise Findability Engine"
git remote set-url origin https://github.com/Anshuman7183/sifarish.git
git fetch
```

3. Change `REPO_URL` in `sifarish/settings.py` to `https://github.com/Anshuman7183/sifarish`. The site's data files hold that link, so build them again, then commit and push:

```powershell
.venv\Scripts\python -m sifarish.build_site --run 2026-W52-main
.venv\Scripts\python -m sifarish.build_site --check
.venv\Scripts\python -m pytest
git add sifarish/settings.py site/data.json site/brands.json
git commit -m "Links to the renamed repository"
git push origin sifarish
```

- **What it breaks:** probably nothing. GitHub sends old links and `git` addresses to the new name, but only while no new repository uses the old name.
- **Undo:** rename it back on the same page, set the old address with `git remote set-url`, and undo the `REPO_URL` commit with `git revert`.

### 3. Set the Pages source

On GitHub: **Settings > Pages > Build and deployment > Source: GitHub Actions**. Do not choose a branch, because that would publish the whole repository.

- **What it breaks:** nothing. No page exists until step 4. Your own site at `anshuman7183.github.io` is a different repository and does not change.
- **Undo:** nothing is published yet, so you can leave the setting as it is.

### 4. Merge and publish

1. On GitHub, open a pull request from `sifarish` to `main`, read it, and choose **Create a merge commit**. That keeps every commit and makes the step easy to undo.
2. **Actions > Publish the site > Run workflow**, branch `main`. The button appears only after the merge.
3. Open https://anshuman7183.github.io/sifarish/ on a computer and a phone. Share the link in a private chat to see its picture.

The workflow runs `validate`, then `build_site --check`, and stops if a data file is missing, holds sample data, or does not match the saved answers and checks. Then it publishes the `site` folder. Until step 5 the page says that the live checker is not available right now. Everything else works.

- **What it breaks:** links to old Typewise file paths on `main` (for example `/blob/main/research/...`) stop working, because those files moved. From now on the results are public on a web page. Search engines and other sites may keep a copy, even after you take it down.
- **Undo the page:** **Settings > Pages**, open the menu next to "Your site is live", choose **Unpublish site**.
- **Undo the merge:** press **Revert** on the merged pull request and merge the revert. The branch and its history stay. To merge the work again later, first revert the revert.

### 5. Start the live checker on Render

`render.yaml` holds every setting: one free web service in Singapore, no disk and no database.

1. Make a second key for it on [console.groq.com](https://console.groq.com/keys). It shares the same free limits, but you can delete it alone.
2. Sign in on [dashboard.render.com](https://dashboard.render.com) with GitHub. Give Render access only to the `sifarish` repository. **Do not add a payment card. If Render asks for one, stop here.**
3. Press **New > Blueprint** and **Connect** next to `sifarish`. Give it any name, and choose the branch `main`.
4. Render lists what it will make. Check that it is one web service, `sifarish-checker`, on the **free** plan.
5. Paste the Groq key where Render asks for `GROQ_API_KEY`. If it does not ask, open the new service afterwards, then **Environment**, and add it there. Never paste a key into a file of the repository, an issue or a chat.
6. Press **Deploy Blueprint** and wait until the service is live. Then check it:

```powershell
Invoke-RestMethod https://sifarish-checker.onrender.com/health    # ok: True
```

7. Open the site, press **Try a real answer**, then ask one question.

If somebody else already uses the name, Render gives the service a different address. Then put that address in `site/checker.json` and in `PUBLIC_CHECKER` in `backend/settings.py`, commit, merge, and run the workflow of step 4 again.

- **What it breaks:** nothing. After every change on `main`, Render starts the new version by itself.
- **Undo:** on Render, open the service, then **Settings**, and suspend or delete it. Delete its key on Groq. The page then says that the checker is not available, and the rest still works.

### 6. Put the Streamlit app back

On [share.streamlit.io](https://share.streamlit.io), press **Create app** and choose:

| Field | Value |
| --- | --- |
| Repository | `Anshuman7183/sifarish` |
| Branch | `main` |
| Main file path | `app.py` |
| App URL | the address from step 1, without `.streamlit.app` |
| Advanced settings | the same Python version and secrets as before |

`app.py` is now a small launcher for `case-studies/typewise/app.py`. Streamlit says an address is normally free again right after its app is deleted. If you get the same one, every old link works again.

- **What it breaks:** if the old address is refused, old links to the dashboard stay broken. Then change the link in `README.md`. Leave the frozen Typewise files as they are.
- **Undo:** delete the new app.

The **Website** field on the GitHub page was set on the same day.

## Sources

- Streamlit, read on 26 December 2026: [renaming](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/rename-your-app), [deleting](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/delete-your-app)
- GitHub, read on 26 December 2026: [renaming a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository), [Pages source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [unpublishing](https://docs.github.com/en/pages/getting-started-with-github-pages/unpublishing-a-github-pages-site)
- Render, read on 29 December 2026: [Blueprints](https://render.com/docs/infrastructure-as-code), [the settings file](https://render.com/docs/blueprint-spec), [the free plan](https://render.com/docs/free)
