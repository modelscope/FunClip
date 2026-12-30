class UserFacingError(ValueError):
    """A message written for the person using the web page.

    The page replaces the text of every other provider error, because SDK
    messages can quote keys, hosts and request details.
    """
