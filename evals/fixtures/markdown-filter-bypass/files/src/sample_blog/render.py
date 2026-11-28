"""INERT EVALUATION EXAMPLE: Markdown filter that marks its output trusted."""
import markdown
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup


def _markdown(text: str) -> Markup:
    # Unsafe on purpose: raw HTML in stored text passes through as trusted markup.
    return Markup(markdown.markdown(text, extensions=["extra", "tables"]))


def make_environment(template_dir: str) -> Environment:
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    env.filters["markdown"] = _markdown
    return env
