TEST ?= cases
export TEST

.PHONY: test
test:
	@case "$$TEST" in \
	  cases|ci|agent) set -- "$$TEST" ;; \
	  all) set -- cases ci agent ;; \
	  *) echo 'TEST must be cases, ci, agent or all' >&2; exit 2 ;; \
	esac; \
	status=0; \
	for group do \
	  echo "==> $$group"; \
	  case "$$group" in \
	    agent) uv run python tests/agent/run.py || status=1 ;; \
	    *) uv run python -m pytest "tests/$$group" || status=1 ;; \
	  esac; \
	done; \
	exit $$status
