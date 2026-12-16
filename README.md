# Todo app: CI with Jenkins, CD with Argo CD

## The whole flow

```
You push code to GitHub
        |
        v
Jenkins (EC2)  ── 1. checks out the code
               ── 2. builds a Docker image (todo-app:v5)
               ── 3. pushes it to Docker Hub
               ── 4. writes the new tag into deploy/deployment.yaml and pushes to GitHub
        |
        v
Argo CD (in Kubernetes on the laptop) sees deployment.yaml changed
        |
        v
Kubernetes pulls the new image from Docker Hub and replaces the old pod
```

Jenkins never touches the cluster. Git is the single source of truth.

## What each file does

| File | Purpose |
|---|---|
| `todo/`, `todo_project/`, `manage.py` | The Django todo app |
| `Dockerfile` | How to package the app into an image |
| `Jenkinsfile` | The four CI stages |
| `deploy/deployment.yaml` | Which image Kubernetes runs |
| `deploy/service.yaml` | Network address for the app |
| `argocd/application.yaml` | Tells Argo CD what to watch |

## Setup

### 1. Accounts and tokens

- Docker Hub account → Account settings → Personal access tokens → create one with **Read & Write**.
- GitHub → Settings → Developer settings → Fine-grained tokens → only this repository, permission **Contents: Read and write**.

Never put a token in this repository.

### 2. Jenkins credentials

Jenkins here uses plain HTTP, so open it through an SSH tunnel before typing tokens:

```powershell
ssh -i "<path-to-key>.pem" -L 8080:localhost:8080 ubuntu@<EC2-public-IP>
```

Leave that window open and browse to `http://localhost:8080`.

**Manage Jenkins → Credentials → System → Global → Add Credentials → Username with password**

| ID | Username | Password |
|---|---|---|
| `dockerhub` | Docker Hub username | Docker Hub token |
| `github` | GitHub username | GitHub token |

### 3. Jenkins job

New Item → `todo-cicd` → **Pipeline** → Definition: **Pipeline script from SCM** → **Git**

- Repository URL: `https://github.com/akshay123-pixle/jenkins-argocd-todo.git`
- Branch: `*/main`
- Script Path: `Jenkinsfile`

Save, then **Build Now** once. After that Jenkins checks GitHub by itself.

### 4. Kubernetes and Argo CD (on the laptop, Docker Desktop running)

```powershell
minikube start --driver=docker
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd wait --for=condition=Available deployment --all --timeout=300s
kubectl apply -f argocd/application.yaml
```

Argo CD web page:

```powershell
# password for user "admin"
$p = kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}"
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p))

kubectl -n argocd port-forward svc/argocd-server 8081:443
```

Open `https://localhost:8081` (accept the certificate warning).

### 5. Open the app

```powershell
kubectl port-forward svc/todo-service 8000:80
```

Open `http://localhost:8000`. The pod shows `ImagePullBackOff` until Jenkins has finished its first build.

## Try the full flow

1. Change the heading in `todo/templates/todo/index.html`.
2. `git pull`, then commit and push. (Pull first: Jenkins also commits to this repo.)
3. Watch Jenkins build, then Argo CD sync (up to a few minutes each).
4. Restart the port-forward and refresh the page.

Tasks are stored inside the pod (SQLite), so they reset on every new deployment.

## Differences from the video

- One repository instead of two, which is easier to follow.
- The video's `sed -i ''` is macOS syntax and fails on Linux. It also replaces the number `32`, so it works only once.
- `[skip ci]` stops Jenkins from rebuilding its own commit.
