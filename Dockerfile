FROM python:3.12-slim

WORKDIR /code
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md /code/
COPY app /code/app
RUN pip install --no-cache-dir .

COPY alembic.ini /code/
COPY migrations /code/migrations

# Usuario sin privilegios; el código sigue siendo de root, así que es de solo lectura para la app.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
