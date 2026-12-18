.PHONY: arrancar parar probar validar-endpoints validar-agentes lint

arrancar:
	docker compose up --build

parar:
	docker compose down

probar:
	docker compose run --rm api python -m compileall -q /app

lint:
	python -m compileall -q api scripts

validar-endpoints:
	python scripts/validar_endpoints.py

validar-agentes:
	python scripts/validar_estado_agentes.py
