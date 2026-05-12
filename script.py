import os
import shutil
import logging
import sys
import uuid
from typing import List

# Configure structured logging at startup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


def get_user_input() -> tuple[str, int]:
    """Get directory path and category selection from user."""
    print("Type the directory you would like to sort your files in\n")
    
    user_dir_path = input("Directory:")
    
    print("\nCategories for sorting:\n")
    print("[1] pdf\n")
    print("[2] jpg\n")
    print("[3] png\n")
    print("[4] svg\n")
    print("[5] docx\n")
    print("[6] pptx\n")
    print("[7] All\n")
    
    num = int(input("Select number: "))
    return user_dir_path, num


def get_extensions(num: int) -> List[str]:
    """Map user selection to file extensions."""
    extensions_map = {
        1: [".pdf"],
        2: [".jpg"],
        3: [".png"],
        4: [".svg"],
        5: [".docx"],
        6: [".pptx"],
        7: [".jpg", ".docx", ".pdf", ".png", ".svg", ".docx", ".pptx"]
    }
    return extensions_map.get(num, [])


def sort_files(
    user_dir_path: str, 
    extensions: List[str],
    operation_id: str
) -> dict:
    """
    Sort files by extension into categorized subdirectories.
    
    Returns a structured result for logging (wide event pattern).
    """
    result = {
        "operation_id": operation_id,
        "source_directory": user_dir_path,
        "categories_selected": len(extensions),
        "extensions_processed": extensions,
        "directories_created": 0,
        "files_moved": 0,
        "errors": [],
        "moved_files": []
    }
    
    # Validate source directory
    if not os.path.isdir(user_dir_path):
        error_msg = f"Invalid directory path: {user_dir_path}"
        result["errors"].append(error_msg)
        logger.error(error_msg, extra={"operation_id": operation_id})
        return result
    
    try:
        files = os.listdir(user_dir_path)
        result["files_scanned"] = len(files)
    except OSError as e:
        error_msg = f"Failed to list directory contents: {e}"
        result["errors"].append(error_msg)
        logger.error(error_msg, extra={"operation_id": operation_id})
        return result
    
    # Process each extension category
    for extension in extensions:
        files_type = [
            file for file in files 
            if os.path.splitext(file)[1].lower() == extension.lower()
        ]
        
        if not files_type:
            logger.info(
                f"No files found for extension {extension}",
                extra={"operation_id": operation_id, "extension": extension}
            )
            continue
        
        dir_path = os.path.join(user_dir_path, extension.lstrip("."))
        
        # Create target directory with error handling
        try:
            os.makedirs(dir_path, exist_ok=True)
            result["directories_created"] += 1
            logger.info(
                f"Created directory: {dir_path}",
                extra={
                    "operation_id": operation_id,
                    "directory": dir_path,
                    "extension": extension
                }
            )
        except OSError as e:
            error_msg = f"Failed to create directory {dir_path}: {e}"
            result["errors"].append(error_msg)
            logger.error(error_msg, extra={"operation_id": operation_id})
            continue
        
        # Move matching files with error handling
        for file_name in files_type:
            file_path = os.path.join(user_dir_path, file_name)
            try:
                shutil.move(file_path, dir_path)
                result["files_moved"] += 1
                result["moved_files"].append({
                    "source": file_path,
                    "destination": dir_path,
                    "filename": file_name
                })
                logger.info(
                    f"Moved file: {file_name}",
                    extra={
                        "operation_id": operation_id,
                        "file": file_name,
                        "source": file_path,
                        "destination": dir_path,
                        "extension": extension
                    }
                )
            except (shutil.Error, OSError) as e:
                error_msg = f"Failed to move file {file_name}: {e}"
                result["errors"].append(error_msg)
                logger.error(
                    error_msg,
                    extra={
                        "operation_id": operation_id,
                        "file": file_name,
                        "error_type": type(e).__name__
                    }
                )
    
    return result


def main():
    """Main entry point with wide event logging."""
    # Generate operation ID for request tracing
    operation_id = str(uuid.uuid4())[:8]
    
    logger.info(
        "File sorter started",
        extra={"operation_id": operation_id, "event": "operation_start"}
    )
    
    try:
        user_dir_path, num = get_user_input()
        extensions = get_extensions(num)
        
        if not extensions:
            logger.error(
                "Invalid category selection",
                extra={"operation_id": operation_id, "selection": num}
            )
            print("Invalid selection. Please choose a number between 1 and 7.")
            return
        
        # Execute sort operation
        result = sort_files(user_dir_path, extensions, operation_id)
        
        # Emit wide event at completion (structured log with full context)
        logger.info(
            "File sort operation completed",
            extra={
                "operation_id": operation_id,
                "event": "operation_complete",
                "directories_created": result["directories_created"],
                "files_moved": result["files_moved"],
                "errors_count": len(result["errors"]),
                "success": len(result["errors"]) == 0
            }
        )
        
        # Print user-friendly summary
        print(f"\n{'='*50}")
        print(f"Operation ID: {operation_id}")
        print(f"Directories created: {result['directories_created']}")
        print(f"Files moved: {result['files_moved']}")
        if result['errors']:
            print(f"Errors encountered: {len(result['errors'])}")
            for err in result['errors']:
                print(f"  - {err}")
        else:
            print("Operation completed successfully!")
        print(f"{'='*50}")
        
    except KeyboardInterrupt:
        logger.info(
            "Operation cancelled by user",
            extra={"operation_id": operation_id, "event": "operation_cancelled"}
        )
        print("\nOperation cancelled.")
    except Exception as e:
        logger.error(
            "Unexpected error occurred",
            extra={
                "operation_id": operation_id,
                "error_type": type(e).__name__,
                "error": str(e)
            }
        )
        raise


if __name__ == "__main__":
    main()
