class CodeLensError(Exception):
    pass

class RepositoryNotFoundError(CodeLensError):
    pass

class IndexingError(CodeLensError):
    pass

class ParseError(CodeLensError):
    pass

class EmbeddingError(CodeLensError):
    pass

class RetrievalError(CodeLensError):
    pass

class InvalidGitHubURLError(CodeLensError):
    pass

class RepositoryTooLargeError(CodeLensError):
    pass

class CloneError(CodeLensError):
    pass
