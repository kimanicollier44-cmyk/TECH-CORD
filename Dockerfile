FROM python:3.12-slim

WORKDIR /app

COPY main.py ./
COPY README.md ABOUT.txt ./

# Pure standard library — nothing to install.
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "main.py"]
CMD ["demo"]
