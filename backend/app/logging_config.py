import logging

_CONFIGURED = False


def configure_logging() -> None:
  global _CONFIGURED
  if _CONFIGURED:
    return

  logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
  )
  _CONFIGURED = True
