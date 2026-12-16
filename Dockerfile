FROM python:3.13-alpine@sha256:3937bd7695668541723d8a034107e9a54b3b709dea5d2b6921a5bff06949171b
RUN apk upgrade --no-cache && pip install --no-cache-dir pytest==9.2.0 bandit==1.9.4 detect-secrets==1.5.0 && python -m pip uninstall -y pip
WORKDIR /tmp
USER 65534
COPY runner.py /runner.py
ENTRYPOINT ["python","-B","/runner.py"]
