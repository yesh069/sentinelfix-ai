FROM python:3.13-slim
RUN pip install --no-cache-dir pytest bandit pip-audit && pip-audit --version
WORKDIR /tmp
USER 65534
COPY runner.py /runner.py
ENTRYPOINT ["python","-B","/runner.py"]
