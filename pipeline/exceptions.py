class PipelineError(Exception):
    pass


class ValidationError(PipelineError):
    pass


class DuplicateRecordError(PipelineError):
    pass


class ExternalServiceError(PipelineError):
    pass
