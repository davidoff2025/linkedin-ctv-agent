from __future__ import annotations


class LinkedInError(RuntimeError):
    pass


class LinkedInAuthError(LinkedInError):
    pass


class LinkedInTokenExpiredError(LinkedInAuthError):
    pass


class LinkedInMissingPermissionError(LinkedInAuthError):
    pass


class LinkedInImageUploadError(LinkedInError):
    pass


class LinkedInPostCreationError(LinkedInError):
    pass


class LinkedInCharacterLimitError(LinkedInError):
    pass
