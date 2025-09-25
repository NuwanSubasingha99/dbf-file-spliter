#!/usr/bin/env python3
"""
Robust DBF File Splitter using alternative approach

Uses simpledbf library for better compatibility.
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Generator
import logging
import csv
import tempfile

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    from simpledbf import Dbf5
except ImportError as e:
    logger.error(f"Required packages not installed. Please install: pip install dbfread simpledbf")
    logger.error(f"Import error: {e}")
    sys.exit(1)


class RobustDBFSplitter:
    """Robust DBF file splitter using simpledbf."""
    
    def __init__(self, input_file: str, output_dir: str = None):
        """Initialize the DBF splitter."""
        self.input_file = Path(input_file)
        if not self.input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")
        
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = self.input_file.parent
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.base_name = self.input_file.stem
        logger.info(f"Initialized splitter for: {self.input_file}")
        logger.info(f"Output directory: {self.output_dir}")
    
    def get_total_records(self) -> int:
        """Get the total number of records in the DBF file."""
        try:
            with DBF(str(self.input_file), encoding='utf-8') as table:
                return len(table)
        except UnicodeDecodeError:
            try:
                with DBF(str(self.input_file), encoding='latin1') as table:
                    return len(table)
            except Exception as e:
                logger.error(f"Error reading DBF file: {e}")
                raise
    
    def read_records_in_chunks(self, chunk_size: int) -> Generator[List[dict], None, None]:
        """Read DBF records in chunks."""
        try:
            encoding = 'utf-8'
            table = DBF(str(self.input_file), encoding=encoding)
        except UnicodeDecodeError:
            encoding = 'latin1'
            table = DBF(str(self.input_file), encoding=encoding)
        
        logger.info(f"Reading with encoding: {encoding}")
        
        chunk = []
        for record in table:
            chunk.append(dict(record))
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []
        
        if chunk:
            yield chunk
    
    def create_dbf_from_records(self, records: List[dict], output_path: str):
        """Create DBF file using simpledbf library."""
        if not records:
            logger.warning("No records to write")
            return
        
        # Get field info from original file
        try:
            original_table = DBF(str(self.input_file), encoding='utf-8')
        except UnicodeDecodeError:
            original_table = DBF(str(self.input_file), encoding='latin1')
        
        # Create temporary CSV file first
        temp_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8')
        
        try:
            # Write records to CSV
            field_names = [field.name for field in original_table.fields]
            writer = csv.DictWriter(temp_csv, fieldnames=field_names)
            writer.writeheader()
            
            for record in records:
                # Clean record data
                clean_record = {}
                for field_name in field_names:
                    value = record.get(field_name)
                    if value is None:
                        clean_record[field_name] = ''
                    elif isinstance(value, str):
                        clean_record[field_name] = value.strip()
                    else:
                        clean_record[field_name] = value
                writer.writerow(clean_record)
            
            temp_csv.close()
            
            # Now convert CSV to DBF using simpledbf
            dbf_out = Dbf5(output_path, new=True)
            
            # Add fields based on original structure
            for field in original_table.fields:
                field_name = field.name
                field_type = field.type
                field_length = field.length
                field_decimal = getattr(field, 'decimal_count', 0)
                
                if field_type == 'C':
                    dbf_out.add_field(field_name, 'C', field_length)
                elif field_type == 'N':
                    if field_decimal > 0:
                        dbf_out.add_field(field_name, 'N', field_length, field_decimal)
                    else:
                        dbf_out.add_field(field_name, 'N', field_length)
                elif field_type == 'D':
                    dbf_out.add_field(field_name, 'D')
                elif field_type == 'L':
                    dbf_out.add_field(field_name, 'L')
                else:
                    dbf_out.add_field(field_name, 'C', field_length)
            
            # Add records to DBF
            for record in records:
                record_data = []
                for field in original_table.fields:
                    field_name = field.name
                    value = record.get(field_name)
                    
                    if value is None:
                        record_data.append(None)
                    elif field.type == 'C':
                        record_data.append(str(value).strip())
                    elif field.type == 'N':
                        if isinstance(value, (int, float)):
                            record_data.append(value)
                        else:
                            try:
                                record_data.append(int(value) if '.' not in str(value) else float(value))
                            except (ValueError, TypeError):
                                record_data.append(0)
                    else:
                        record_data.append(value)
                
                dbf_out.write(record_data)
            
            dbf_out.close()
            logger.info(f"Created {output_path} with {len(records)} records")
            
        except Exception as e:
            logger.error(f"Error creating DBF file: {e}")
            raise
        finally:
            # Clean up temp CSV
            try:
                os.unlink(temp_csv.name)
            except:
                pass
    
    def split_file(self, rows_per_chunk: int) -> List[str]:
        """Split the DBF file into smaller files."""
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
        description="Split DBF files into smaller DBF chunks based on row count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python robust_dbf_splitter.py input.dbf -r 1000
  python robust_dbf_splitter.py input.dbf -r 5000 -o ./output/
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
        if args.rows <= 0:
            raise ValueError("Number of rows must be positive")
        
        splitter = RobustDBFSplitter(args.input_file, args.output)
        created_files = splitter.split_file(args.rows)
        
        if created_files:
            print(f"\nSuccessfully created {len(created_files)} DBF files:")
            for file_path in created_files:
                print(f"  - {file_path}")
        else:
            print("No files were created (file might be smaller than chunk size)")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()