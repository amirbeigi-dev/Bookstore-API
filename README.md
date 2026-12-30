# Bookstore API

A small REST API for a book catalogue, built with Flask and MongoDB and set up to run on Kubernetes.

```mermaid
flowchart LR
    U[Client] --> S[API Service]
    subgraph bookstore namespace
        S --> A[Flask + Gunicorn]
        A --> M[MongoDB Service]
        M --> D[(MongoDB StatefulSet)]
        D --> V[1 GiB volume]
        K[Secret] -.-> A
        K -.-> D
    end
```

## Endpoints

| Method | Path | Result |
| --- | --- | --- |
| GET | `/books` | All books |
| POST | `/books` | Adds a book. 400 if a field is wrong, 409 if the ISBN exists |
| GET | `/books/{isbn}` | One book, or 404 |
| DELETE | `/books/{isbn}` | 204, or 404 |
| GET | `/health` | Checks the database too. Used as the readiness probe |
| GET | `/live` | Checks the web server only. Used as the liveness probe |

`isbn` and `title` are required. If the database cannot be reached, the API answers 503.

## Run it on Kubernetes

You need Docker, `kubectl` and a local cluster such as Minikube.

```bash
minikube start
docker build -t flask-bookstore:1.0 .
minikube image load flask-bookstore:1.0

kubectl apply -f k8s/00-namespace.yaml
./create-secret.sh                 # generates new passwords
kubectl apply -f k8s/
kubectl wait --for=condition=ready pod --all -n bookstore --timeout=180s

kubectl port-forward -n bookstore svc/flask-bookstore 8080:80
```

Then, in another terminal:

```bash
curl localhost:8080/books
curl -X POST localhost:8080/books -H 'Content-Type: application/json' \
  -d '{"isbn": "978-0261103573", "title": "The Fellowship of the Ring"}'
```

On its first start, MongoDB creates the API's own user, a unique index on `isbn` and nine sample books. The passwords are set at that point, so to change them, delete the namespace and start again:

```bash
kubectl delete namespace bookstore
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

These run the API against an in-memory stand-in for MongoDB, so they need no database.

On every push, GitHub Actions also deploys everything to a real [kind](https://kind.sigs.k8s.io/) cluster, calls each endpoint, deletes the MongoDB pod and checks that a saved book is still there. To run the same endpoint checks on your own copy:

```bash
./tests/smoke.sh http://localhost:8080
```

## Limitations

There is no login, so anyone who can reach the API can add and delete books. It is meant for local use.

I built this for AIN3003 at Bahçeşehir University.

## License

[MIT](LICENSE)
