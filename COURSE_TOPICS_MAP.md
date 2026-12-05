# ELEC 4 Course Topics Map

## Ian backend topics

- Variables and data types: configuration, models, API payloads, and report calculations.
- Arithmetic: survival-rate formula and count totals.
- Strings and string methods: validation and normalized input in `app/utils/validation.py`.
- Conditionals: authentication, authorization, validation, and zero-total handling.
- Loops: seed data, validation counts, report totals, and test setup.
- Lists, tuples, dictionaries, and sets: JSON payloads, count validation, and allowed roles.
- Functions and modules: route functions, services, utilities, and application factory.
- Exception handling: validation and HTTP error handlers.
- File I/O: SQLite database and environment/configuration files.
- Classes and objects: SQLAlchemy models and application configuration.
- Constructors: model construction from API payloads.
- Instance variables and encapsulation: model fields and password methods.
- Inheritance: SQLAlchemy model mixins and Flask blueprint classes.
- Polymorphism: shared model `to_dict()` interfaces and validation helpers.
- Recursion: not added because no real application need exists.

## Heart frontend topics

- Variables and data types: browser state, API responses, form values, user roles, and chart values.
- Arithmetic: chart scaling, monitoring totals, and survival display calculations.
- Strings and string methods: route names, response messages, HTML escaping, date formatting, and input validation.
- Conditionals: authentication checks, role-based navigation, empty states, API error states, and optional map coordinates.
- Loops: rendering tables, navigation, chart bars, report rows, form fields, and site markers.
- Lists, tuples, dictionaries, and sets: API payload lists, option lists, field definitions, response objects, and species monitoring totals.
- Functions and modules: UI rendering functions, API helper functions, dialog helpers, and browser JavaScript modules.
- Exception handling: fetch failures, invalid JSON responses, expired sessions, and dialog submission errors.
- File I/O: browser local storage for the access token and user session; no placeholder production files.
- Classes and objects: Flask-rendered templates, JavaScript UI objects, and Leaflet map marker objects.
