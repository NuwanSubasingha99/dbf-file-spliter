#!/usr/bin/env python3
"""
Simple DBF File Splitter

A Python script to split large DBF files into smaller chunks based on row count.
"""

import os
import sys
import argparse
from pathlib import Path
import logging
import csv

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
except ImportError:
    logger.error("Required package not installed. Please install: pip install dbfread")
    sys.exit(1)


class SimpleDBFSplitter:
    """Simple class to handle DBF file splitting operations."""
    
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
            try:
                with DBF(str(self.input_file), encoding='latin1') as table:
                    return len(table)
            except Exception as e:
                logger.error(f"Error reading DBF file: {e}")
                raise
    
    def export_to_csv(self, csv_path: str, records: list):
        """Export records to CSV format."""
        if not records:
            return
        
        # Get field names from first record
        field_names = list(records[0].keys())
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=field_names)
            writer.writeheader()
            for record in records:
                # Clean up the record data
                clean_record = {}
                for key, value in record.items():
                    if value is None:
                        clean_record[key] = ''
                    else:
                        clean_record[key] = str(value).strip()
                writer.writerow(clean_record)
        
        logger.info(f"Exported {len(records)} records to CSV: {csv_path}")
    
    def split_file(self, rows_per_chunk: int) -> list:
        """
        Split the DBF file into smaller CSV files.
        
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
        
        # Read the DBF file
        try:
            table = DBF(str(self.input_file), encoding='utf-8')
        except UnicodeDecodeError:
            table = DBF(str(self.input_file), encoding='latin1')
        
        created_files = []
        chunk_number = 1
        current_chunk = []
        
        for record in table:
            current_chunk.append(dict(record))
            
            if len(current_chunk) >= rows_per_chunk:
                # Save this chunk
                output_filename = f"{self.base_name}_part{chunk_number:03d}.csv"
                output_path = self.output_dir / output_filename
                
                logger.info(f"Creating chunk {chunk_number}/{chunks_needed}: {output_filename}")
                
                try:
                    self.export_to_csv(str(output_path), current_chunk)
                    created_files.append(str(output_path))
                    chunk_number += 1
                    current_chunk = []
                except Exception as e:
                    logger.error(f"Error creating chunk {chunk_number}: {e}")
                    raise
        
        # Don't forget the last chunk if it has records
        if current_chunk:
            output_filename = f"{self.base_name}_part{chunk_number:03d}.csv"
            output_path = self.output_dir / output_filename
            
            logger.info(f"Creating final chunk {chunk_number}/{chunks_needed}: {output_filename}")
            
            try:
                self.export_to_csv(str(output_path), current_chunk)
                created_files.append(str(output_path))
            except Exception as e:
                logger.error(f"Error creating final chunk: {e}")
                raise
        
        logger.info(f"Successfully split file into {len(created_files)} CSV chunks")
        return created_files


def main():
    """Main function to handle command-line usage."""
    parser = argparse.ArgumentParser(
        description="Split DBF files into smaller CSV chunks based on row count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python simple_dbf_splitter.py input.dbf -r 1000
  python simple_dbf_splitter.py input.dbf -r 5000 -o ./output/
  python simple_dbf_splitter.py large_file.dbf --rows 2500 --output ./split_files/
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
        splitter = SimpleDBFSplitter(args.input_file, args.output)
        created_files = splitter.split_file(args.rows)
        
        if created_files:
            print(f"\nSuccessfully created {len(created_files)} CSV files:")
            for file_path in created_files:
                print(f"  - {file_path}")
            print("\nNote: Files are saved as CSV format for compatibility.")
        else:
            print("No files were created (file might be smaller than chunk size)")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()