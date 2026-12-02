"""Errors of CohMetrix.analyze."""


class UnsupportedInput(ValueError):
    """the document cannot be processed: another language, or UD version 1 input (DUUI: HTTP 422)"""


class InvalidParameter(ValueError):
    """an option has an invalid value (DUUI: HTTP 400)"""
