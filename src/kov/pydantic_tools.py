from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from pathlib import Path
import asyncio
import os
from datetime import datetime


# Pydantic models for tool parameters
class ReadFileParams(BaseModel):
    file_path: str = Field(..., description="Path to the file to read")
    
    @validator('file_path')
    def validate_file_path(cls, v):
        if not v.strip():
            raise ValueError("File path cannot be empty")
        path = Path(v).expanduser().resolve()
        if not path.exists():
            raise ValueError(f"File does not exist: {v}")
        if path.is_dir():
            raise ValueError(f"Path is a directory, not a file: {v}")
        return str(path)


class WriteFileParams(BaseModel):
    file_path: str = Field(..., description="Path to the file to write")
    content: str = Field(..., description="Content to write to the file")
    mode: Literal["write", "append"] = Field(default="write", description="Write mode")
    
    @validator('file_path')
    def validate_file_path(cls, v):
        if not v.strip():
            raise ValueError("File path cannot be empty")
        return v
    
    @validator('content')
    def validate_content(cls, v):
        if len(v) > 1_000_000:  # 1MB limit
            raise ValueError("Content too large (max 1MB)")
        return v


class ListDirectoryParams(BaseModel):
    directory_path: str = Field(default=".", description="Directory path to list")
    recursive: bool = Field(default=False, description="List recursively")
    
    @validator('directory_path')
    def validate_directory_path(cls, v):
        path = Path(v).expanduser().resolve()
        if not path.exists():
            raise ValueError(f"Directory does not exist: {v}")
        if not path.is_dir():
            raise ValueError(f"Path is not a directory: {v}")
        return str(path)


class ExecuteCommandParams(BaseModel):
    command: str = Field(..., description="Shell command to execute")
    working_dir: Optional[str] = Field(None, description="Working directory")
    
    @validator('command')
    def validate_command(cls, v):
        if not v.strip():
            raise ValueError("Command cannot be empty")
        
        # Security: Block dangerous commands
        dangerous = ["rm -rf /", "sudo rm", "mkfs", "dd if=", "> /dev/"]
        if any(danger in v.lower() for danger in dangerous):
            raise ValueError(f"Dangerous command blocked: {v}")
        return v
    
    @validator('working_dir')
    def validate_working_dir(cls, v):
        if v is None:
            return v
        path = Path(v).expanduser().resolve()
        if not path.exists():
            raise ValueError(f"Working directory does not exist: {v}")
        if not path.is_dir():
            raise ValueError(f"Working directory is not a directory: {v}")
        return str(path)


class EmptyParams(BaseModel):
    """For tools that take no parameters"""
    pass


# Type-safe async tool implementations
async def typed_read_file(params: ReadFileParams) -> str:
    """Type-safe async file reading."""
    try:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, Path(params.file_path).read_text)
    except Exception as e:
        return f"Error reading file: {str(e)}"


async def typed_write_file(params: WriteFileParams) -> str:
    """Type-safe async file writing."""
    try:
        def _write():
            path = Path(params.file_path).expanduser().resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            
            if params.mode == "append":
                with open(path, 'a') as f:
                    f.write(params.content)
            else:
                with open(path, 'w') as f:
                    f.write(params.content)
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _write)
        return f"Successfully {'appended to' if params.mode == 'append' else 'wrote'} {params.file_path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"


async def typed_list_directory(params: ListDirectoryParams) -> str:
    """Type-safe async directory listing."""
    try:
        def _list_dir():
            path = Path(params.directory_path)
            items = []
            
            if params.recursive:
                for item in path.rglob('*'):
                    items.append(str(item))
            else:
                for item in path.iterdir():
                    items.append(str(item))
            
            return '\n'.join(sorted(items))
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _list_dir)
    except Exception as e:
        return f"Error listing directory: {str(e)}"


async def typed_execute_command(params: ExecuteCommandParams) -> str:
    """Type-safe async command execution."""
    try:
        process = await asyncio.create_subprocess_shell(
            params.command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=params.working_dir
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode == 0:
            return stdout.decode()
        else:
            return f"Command failed (exit {process.returncode}): {stderr.decode()}"
            
    except Exception as e:
        return f"Error executing command: {str(e)}"


def typed_get_current_time(params: EmptyParams) -> str:
    """Type-safe current time."""
    return datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")


def typed_get_working_directory(params: EmptyParams) -> str:
    """Type-safe working directory."""
    return str(Path.cwd())
