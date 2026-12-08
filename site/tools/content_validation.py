"""Shared route validation for the builder and standalone editorial renderer."""
import re


def validate_slug(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
        raise ValueError('Invalid content slug')


def validate_editorial(data):
    slugs, ids = set(), set()
    for article in data['articles']:
        validate_slug(article['slug'])
        validate_slug(article['id'])
        if article['slug'] in slugs or article['id'] in ids:
            raise ValueError('Duplicate article slug or ID')
        slugs.add(article['slug'])
        ids.add(article['id'])
