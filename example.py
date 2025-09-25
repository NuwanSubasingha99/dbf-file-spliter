#!/usr/bin/env python3
"""
Example usage of the DBF File Splitter

This script demonstrates how to use the DBFSplitter class programmatically.
"""

import os
from pathlib import Path
from dbf_splitter import DBFSplitter


def example_usage():
    """Example of using the DBFSplitter class."""
    
    # Example 1: Basic usage with default output directory
    print("Example 1: Basic usage")
    print("=" * 50)
    
    # Replace 'sample.dbf' with your actual DBF file path
    input_file = "sample.dbf"
    
    if os.path.exists(input_file):
        try:
            # Create splitter instance
            splitter = DBFSplitter(input_file)
            
            # Get total records (optional - for information)
            total_records = splitter.get_total_records()
            print(f"Total records in {input_file}: {total_records:,}")
            
            # Split the file into chunks of 1000 records each
            created_files = splitter.split_file(rows_per_chunk=1000)
            
            print(f"Created {len(created_files)} files:")
            for file_path in created_files:
                print(f"  - {file_path}")
                
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"File {input_file} not found. Please create a sample DBF file first.")
    
    print("\n")
    
    # Example 2: Custom output directory
    print("Example 2: Custom output directory")
    print("=" * 50)
    
    if os.path.exists(input_file):
        try:
            # Create output directory
            output_dir = "split_output"
            
            # Create splitter with custom output directory
            splitter = DBFSplitter(input_file, output_dir)
            
            # Split into chunks of 500 records each
            created_files = splitter.split_file(rows_per_chunk=500)
            
            print(f"Created {len(created_files)} files in '{output_dir}' directory:")
            for file_path in created_files:
                print(f"  - {file_path}")
                
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"File {input_file} not found.")
    
    print("\n")
    
    # Example 3: Error handling
    print("Example 3: Error handling")
    print("=" * 50)
    
    try:
        # Try to split a non-existent file (will raise an error)
        splitter = DBFSplitter("non_existent_file.dbf")
    except FileNotFoundError as e:
        print(f"Caught expected error: {e}")
    
    print("\n")


def create_sample_dbf():
    """Create a sample DBF file for testing purposes."""
    try:
        import dbf
        
        # Create a sample DBF file with some test data
        sample_file = "sample.dbf"
        
        # Define the table structure
        table = dbf.Table(sample_file, 'id N(6); name C(30); age N(3); city C(20); salary N(10,2)')
        table.open()
        
        # Add sample data
        sample_data = [
            (1, 'John Doe', 30, 'New York', 50000.00),
            (2, 'Jane Smith', 25, 'Los Angeles', 55000.50),
            (3, 'Bob Johnson', 35, 'Chicago', 60000.75),
            (4, 'Alice Brown', 28, 'Houston', 52000.25),
            (5, 'Charlie Wilson', 42, 'Phoenix', 65000.00),
            (6, 'Diana Davis', 33, 'Philadelphia', 58000.80),
            (7, 'Edward Miller', 29, 'San Antonio', 54000.30),
            (8, 'Fiona Garcia', 31, 'San Diego', 59000.90),
            (9, 'George Martinez', 36, 'Dallas', 61000.40),
            (10, 'Helen Rodriguez', 27, 'San Jose', 56000.60),
        ]
        
        for record in sample_data:
            table.append(record)
        
        table.close()
        
        print(f"Created sample DBF file: {sample_file}")
        print(f"Contains {len(sample_data)} records")
        
        return sample_file
        
    except ImportError:
        print("dbf package not installed. Run: pip install dbf")
        return None
    except Exception as e:
        print(f"Error creating sample file: {e}")
        return None


if __name__ == "__main__":
    print("DBF File Splitter - Example Usage")
    print("=" * 60)
    print()
    
    # Create a sample DBF file if it doesn't exist
    if not os.path.exists("sample.dbf"):
        print("Creating sample DBF file...")
        create_sample_dbf()
        print()
    
    # Run examples
    example_usage()
    
    print("Examples completed!")
    print("\nTo use the command-line interface:")
    print("python dbf_splitter.py sample.dbf -r 5")
    print("python dbf_splitter.py sample.dbf -r 3 -o ./output_folder/")
