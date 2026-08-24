from dataclasses import dataclass
from typing import List

from app.parsing.parsers.base import ParseResult, ParsedSymbol
from app.database.models import SymbolType

@dataclass
class CodeChunkData:
    symbol_qualified_name: str
    content: str
    chunk_index: int
    metadata: dict
    start_line: int
    end_line: int

class SemanticChunker:
    MAX_CHUNK_TOKENS = 512

    def estimate_tokens(self, text: str) -> int:
        return len(text) // 4

    def chunk_symbol(self, symbol: ParsedSymbol, file_path: str, language: str) -> List[CodeChunkData]:
        chunks = []
        
        if not symbol.source_code:
            return chunks

        header = f"# File: {file_path}\n# Symbol: {symbol.name} ({symbol.symbol_type.name})\n\n"
        
        if self.estimate_tokens(symbol.source_code) <= self.MAX_CHUNK_TOKENS:
            content = header + symbol.source_code
            chunks.append(CodeChunkData(
                symbol_qualified_name=symbol.qualified_name,
                content=content,
                chunk_index=0,
                metadata={"language": language},
                start_line=symbol.start_line,
                end_line=symbol.end_line
            ))
            return chunks

        lines = symbol.source_code.split('\n')
        current_chunk_lines = []
        current_tokens = 0
        chunk_idx = 0
        current_start_line = symbol.start_line
        
        for i, line in enumerate(lines):
            line_tokens = self.estimate_tokens(line + '\n')
            
            if current_tokens + line_tokens > self.MAX_CHUNK_TOKENS and current_chunk_lines and line.strip() == '':
                content = header + '\n'.join(current_chunk_lines)
                chunks.append(CodeChunkData(
                    symbol_qualified_name=symbol.qualified_name,
                    content=content,
                    chunk_index=chunk_idx,
                    metadata={"language": language},
                    start_line=current_start_line,
                    end_line=current_start_line + len(current_chunk_lines) - 1
                ))
                chunk_idx += 1
                current_chunk_lines = []
                current_tokens = 0
                current_start_line = symbol.start_line + i
                
            current_chunk_lines.append(line)
            current_tokens += line_tokens
            
        if current_chunk_lines:
            content = header + '\n'.join(current_chunk_lines)
            chunks.append(CodeChunkData(
                symbol_qualified_name=symbol.qualified_name,
                content=content,
                chunk_index=chunk_idx,
                metadata={"language": language},
                start_line=current_start_line,
                end_line=current_start_line + len(current_chunk_lines) - 1
            ))
            
        return chunks

    def chunk_parse_result(self, result: ParseResult) -> List[CodeChunkData]:
        chunks = []
        for symbol in result.symbols:
            if symbol.symbol_type in (SymbolType.FUNCTION, SymbolType.CLASS, SymbolType.METHOD):
                symbol_chunks = self.chunk_symbol(symbol, result.file_path, result.language.name)
                chunks.extend(symbol_chunks)
        return chunks
