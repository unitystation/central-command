from django.core.validators import RegexValidator
from django.utils.deconstruct import deconstructible

from accounts.validators import IDENTIFIER_REGEX


@deconstructible()
class ForkNameValidator(RegexValidator):
    regex = IDENTIFIER_REGEX
    message = (
        "Enter a valid fork name. It needs at least 3 characters: English letters, numbers, dots, dashes or underscores."
    )
