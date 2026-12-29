import json

from blog_api.main import create_app


def main() -> None:
    """Export the application's OPENAPI schema to standard output."""
    schema = create_app().openapi()
    print(json.dumps(schema, indent=2))


if __name__ == "__main__":
    main()
