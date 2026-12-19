.PHONY: backend-test frontend-build frontend-test security-scan verify

backend-test:
	cd backend && pytest -v

frontend-build:
	cd frontend && npm run build

frontend-test:
	cd frontend && npm test

security-scan:
	cd backend && bandit -r app -ll

verify: backend-test frontend-build frontend-test
