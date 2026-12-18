class AIServiceError(Exception):
    """Base exception for anything that goes wrong while talking to the AI provider."""


class AIServiceConfigurationError(AIServiceError):
    """Raised when the OpenAI API key is missing or the service is not configured."""


class AIExtractionError(AIServiceError):
    """Raised when the model response could not be parsed into the expected structure."""


class ResumeParsingError(AIServiceError):
    """Raised when the uploaded PDF resume could not be read."""
