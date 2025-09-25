#!/usr/bin/env python3
"""
DBF File Splitter

A Python script to split large DBF files into smaller chunks based on row count.
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Generator, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import dbf
except ImportError:
    logger.error("Required packages not installed. Please install: pip install dbfread dbf")
    sys.exit(1)


class DBFSplitter:
    """Class to handle DBF file splitting operations."""
    
    def __init__(self, input_file: str, output_dir: str = None):
        """
        Initialize the DBF splitter.
        
        Args:
            input_file: Path to the input DBF file
            output_dir: Directory to save split files (defaults to input file directory)
        """
        self.input_file = Path(input_file)
        if not self.input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")
        
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = self.input_file.parent
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get file info
        self.base_name = self.input_file.stem
        logger.info(f"Initialized splitter for: {self.input_file}")
        logger.info(f"Output directory: {self.output_dir}")
    
    def get_total_records(self) -> int:
        """Get the total number of records in the DBF file."""
        try:
            with DBF(str(self.input_file), encoding='utf-8') as table:
                return len(table)
        except UnicodeDecodeError:
            # Try with different encoding if UTF-8 fails
            try:
                with DBF(str(self.input_file), encoding='latin1') as table:
                    return len(table)
            except Exception as e:
                logger.error(f"Error reading DBF file: {e}")
                raise
    
    def read_records_in_chunks(self, chunk_size: int) -> Generator[List[dict], None, None]:
        """
        Read DBF records in chunks.
        
        Args:
            chunk_size: Number of records per chunk
            
        Yields:
            List of records for each chunk
        """
        try:
            # Try UTF-8 encoding first
            encoding = 'utf-8'
            table = DBF(str(self.input_file), encoding=encoding)
        except UnicodeDecodeError:
            # Fall back to latin1 if UTF-8 fails
            encoding = 'latin1'
            table = DBF(str(self.input_file), encoding=encoding)
        
        logger.info(f"Reading with encoding: {encoding}")
        
        chunk = []
        for record in table:
            chunk.append(dict(record))
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []
        
        # Don't forget the last chunk if it has records
        if chunk:
            yield chunk
    
    def create_dbf_from_records(self, records: List[dict], output_path: str):
        """
        Create a new DBF file from a list of records using a more compatible approach.
        
        Args:
            records: List of record dictionaries
            output_path: Path for the output DBF file
        """
        if not records:
            logger.warning("No records to write")
            return
        
        # Get field information from the original file
        try:
            # Try UTF-8 encoding first
            original_table = DBF(str(self.input_file), encoding='utf-8')
        except UnicodeDecodeError:
            # Fall back to latin1 if UTF-8 fails
            original_table = DBF(str(self.input_file), encoding='latin1')
        
        # Create field specifications using a more reliable approach
        field_specs = []
        field_names = []
        
        for field in original_table.fields:
            field_name = field.name
            field_names.append(field_name)
            field_type = field.type
            field_length = field.length
            field_decimal = getattr(field, 'decimal_count', 0)
            
            # Create field specification tuples (the original approach should work)
            if field_type == 'C':  # Character
                field_specs.append((field_name, 'C', field_length))
            elif field_type == 'N':  # Numeric
                if field_decimal > 0:
                    field_specs.append((field_name, 'N', field_length, field_decimal))
                else:
                    field_specs.append((field_name, 'N', field_length))
            elif field_type == 'D':  # Date
                field_specs.append((field_name, 'D'))
            elif field_type == 'L':  # Logical
                field_specs.append((field_name, 'L'))
            elif field_type == 'M':  # Memo
                field_specs.append((field_name, 'M'))
            else:
                # Default to character for unknown types
                field_specs.append((field_name, 'C', max(10, field_length)))
        
        # Create the new DBF file
        new_table = None
        try:
            new_table = dbf.Table(output_path, field_specs)
            new_table.open()
            
            for record in records:
                # Create record tuple in field order with proper data handling
                record_values = []
                for i, field_name in enumerate(field_names):
                    value = record.get(field_name)
                    field_info = original_table.fields[i]
                    
                    # Handle None values
                    if value is None:
                        record_values.append(None)
                        continue
                    
                    # Handle different field types properly
                    if field_info.type == 'C':  # Character
                        if isinstance(value, str):
                            # Clean string: remove null bytes and control characters
                            cleaned = ''.join(char for char in value if ord(char) >= 32 or char in '\t\n\r')
                            # Truncate to field length if necessary
                            cleaned = cleaned[:field_info.length]
                            record_values.append(cleaned)
                        else:
                            record_values.append(str(value)[:field_info.length])
                    
                    elif field_info.type == 'N':  # Numeric
                        try:
                            if isinstance(value, (int, float)):
                                record_values.append(value)
                            else:
                                # Try to convert string to number
                                if '.' in str(value) or field_info.decimal_count > 0:
                                    record_values.append(float(value))
                                else:
                                    record_values.append(int(value))
                        except (ValueError, TypeError):
                            record_values.append(0)  # Default to 0 for numeric fields
                    
                    elif field_info.type == 'D':  # Date
                        record_values.append(value)
                    
                    elif field_info.type == 'L':  # Logical
                        if isinstance(value, bool):
                            record_values.append(value)
                        elif isinstance(value, str):
                            record_values.append(value.upper() in ['T', 'TRUE', 'Y', 'YES', '1'])
                        else:
                            record_values.append(bool(value))
                    
                    else:  # Default handling
                        record_values.append(value)
                
                # Append the record
                new_table.append(tuple(record_values))
            
            logger.info(f"Created {output_path} with {len(records)} records")
            
        except Exception as e:
            logger.error(f"Error creating DBF file: {e}")
            logger.error(f"Field specs: {field_specs}")
            raise
        finally:
            if new_table and not new_table.closed:
                new_table.close()
    
    def split_file(self, rows_per_chunk: int) -> List[str]:
        """
        Split the DBF file into smaller files.
        
        Args:
            rows_per_chunk: Number of rows per output file
            
        Returns:
            List of created file paths
        """
        total_records = self.get_total_records()
        logger.info(f"Total records in file: {total_records:,}")
        
        if rows_per_chunk >= total_records:
            logger.warning(f"Chunk size ({rows_per_chunk}) >= total records ({total_records}). No splitting needed.")
            return []
        
        chunks_needed = (total_records + rows_per_chunk - 1) // rows_per_chunk
        logger.info(f"Will create {chunks_needed} chunks of {rows_per_chunk} rows each")
        
        created_files = []
        chunk_number = 1
        
        for chunk_records in self.read_records_in_chunks(rows_per_chunk):
            output_filename = f"{self.base_name}_part{chunk_number:03d}.dbf"
            output_path = self.output_dir / output_filename
            
            logger.info(f"Creating chunk {chunk_number}/{chunks_needed}: {output_filename}")
            
            try:
                self.create_dbf_from_records(chunk_records, str(output_path))
                created_files.append(str(output_path))
                chunk_number += 1
            except Exception as e:
                logger.error(f"Error creating chunk {chunk_number}: {e}")
                raise
        
        logger.info(f"Successfully split file into {len(created_files)} chunks")
        return created_files


def main():
    """Main function to handle command-line usage."""
    parser = argparse.ArgumentParser(
        description="Split DBF files into smaller chunks based on row count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dbf_splitter.py input.dbf -r 1000
  python dbf_splitter.py input.dbf -r 5000 -o ./output/
  python dbf_splitter.py large_file.dbf --rows 2500 --output ./split_files/
        """
    )
    
    parser.add_argument('input_file', help='Path to the input DBF file')
    parser.add_argument('-r', '--rows', type=int, default=1000,
                        help='Number of rows per output file (default: 1000)')
    parser.add_argument('-o', '--output', 
                        help='Output directory (default: same as input file)')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Validate arguments
        if args.rows <= 0:
            raise ValueError("Number of rows must be positive")
        
        # Create splitter and split the file
        splitter = DBFSplitter(args.input_file, args.output)
        created_files = splitter.split_file(args.rows)
        
        if created_files:
            print(f"\nSuccessfully created {len(created_files)} files:")
            for file_path in created_files:
                print(f"  - {file_path}")
        else:
            print("No files were created (file might be smaller than chunk size)")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
