class InterviewException(Exception):
    """Base exception for interview errors"""
    pass

class ProviderException(Exception):
    """Exception for AI provider errors"""
    pass

class SessionNotFoundException(Exception):
    """Exception when session is not found"""
    pass

class TimeoutException(Exception):
    """Exception for interview timeout"""
    pass