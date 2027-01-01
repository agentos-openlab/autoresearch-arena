FROM rceval/mountaincar-scorer:0229047c137f

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

# The base image already carries the pinned JAX/flax/gymnax/optax stack used by
# the MountainCar evaluator. Install AIDE without its heavy extras on top.
COPY . /opt/framework
RUN pip install --no-deps /opt/framework \
    && pip install \
        'black~=26.3.1' 'openai>=1.69.0' 'anthropic>=0.86.0' \
        'scikit-learn' 'jsonschema' 'dataclasses_json>=0.6.4' 'omegaconf>=2.3.0' \
        'rich==13.7.0' 'funcy==2.0' 'humanize==4.8.0' 'shutup>=0.2.0' \
        'tqdm==4.66.3' 'coolname>=2.2.0' 'igraph>=0.11.3' 'genson>=1.2.0' \
        'backoff' 'PyYAML' 'requests>=2.32.4' 'loguru==0.7.2'

WORKDIR /workspace
