FROM public.ecr.aws/docker/library/python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# The built-in build context is the pinned AIDE checkout. AIDE's upstream
# requirements include torch/fastai and other agent extras that PsyDefDetect's
# tabular scaffold does not need; install the package without dependencies and
# then only the imports used by the native journal/search path.
COPY . /opt/framework
RUN pip install --no-deps /opt/framework \
    && pip install \
        'black~=26.3.1' 'openai>=1.69.0' 'anthropic>=0.86.0' \
        'pandas==2.1.4' 'numpy==1.26.2' 'scikit-learn==1.5.0' 'scipy==1.11.4' \
        'jsonschema==4.19.2' 'dataclasses_json>=0.6.4' 'omegaconf>=2.3.0' \
        'rich==13.7.0' 'funcy==2.0' 'humanize==4.8.0' 'shutup>=0.2.0' \
        'tqdm==4.66.3' 'coolname>=2.2.0' 'igraph>=0.11.3' 'genson>=1.2.0' \
        'backoff' 'PyYAML' 'requests>=2.32.4' 'loguru==0.7.2'

WORKDIR /workspace
