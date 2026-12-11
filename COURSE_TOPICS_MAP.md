# ELEC 4 Course Topics Map
| Topic | File | Function or example |
|---|---|---|
| Variables/types/comments/input | `config.py`, `app/models.py` | Config values, SQLAlchemy fields, model constructor input |
| Arithmetic | `app/services/survival_service.py` | `calculate_survival_rate()` uses division and multiplication |
| Strings/string methods | `app/utils/validation.py` | `strip()`, length checks, required-string validation |
| if/elif/else | `pipeline/process.py` | `_classify()` returns Excellent/Good/Fair/Poor |
| while/for/break/continue | `scripts/seed.py`, `pipeline/validate.py`, `app/services/external_api.py` | `seed_database()` fills required counts with `while`; `ValidateStage.run()` loops and continues on rejected rows; `ExternalAPI._cached_get()` retries and breaks after success |
| lists/tuples/dicts/sets | `scripts/seed.py`, `pipeline/clean.py` | seeded lists, dict payloads, duplicate-ID set |
| functions/modules | `app/routes/*.py`, `app/services/*.py` | Blueprints and short service functions |
| exceptions | `pipeline/exceptions.py` | custom PipelineError hierarchy |
| try/except/else/finally | `pipeline/validate.py` | row validation without stopping later rows |
| file I/O | `pipeline/acquire.py`, `pipeline/store.py` | CSV acquisition and JSON/CSV report writes |
| recursion | `pipeline/process.py` | `_nested_rollup()` walks the nested region/municipality/site tree |
| classes/objects/constructors | `app/models.py`, `pipeline/base.py` | SQLAlchemy models and PipelineStage |
| access modifiers | `pipeline/base.py` | `_log()` protected, `__timer` private |
| inheritance/polymorphism | `pipeline/base.py`, `pipeline/*stage modules` | abstract PipelineStage subclass implementations |
| Git/GitHub | Repository + deployment files | version control, branches, and hosted source |
