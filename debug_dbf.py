#!/usr/bin/env python3
"""
Debug DBF File to understand the data structure
"""

import sys
from dbfread import DBF

def debug_dbf(filename):
    """Debug the DBF file to see what's causing issues."""
    print(f"Debugging DBF file: {filename}")
    
    try:
        # Try UTF-8 first
        table = DBF(filename, encoding='utf-8')
    except UnicodeDecodeError:
        # Fall back to latin1
        table = DBF(filename, encoding='latin1')
        print("Using latin1 encoding")
    
    print(f"\nTotal records: {len(table)}")
    print(f"Field count: {len(table.fields)}")
    
    print("\nField information:")
    for i, field in enumerate(table.fields):
        print(f"  {i}: {field.name} - Type: {field.type}, Length: {field.length}")
        if hasattr(field, 'decimal_count'):
            print(f"      Decimal: {field.decimal_count}")
    
    print("\nFirst 3 records:")
    for i, record in enumerate(table):
        if i >= 3:
            break
        print(f"\nRecord {i+1}:")
        for field_name, value in record.items():
            print(f"  {field_name}: {repr(value)} (type: {type(value)})")
    
    print("\nLast record:")
    records = list(table)
    if records:
        last_record = records[-1]
        for field_name, value in last_record.items():
            print(f"  {field_name}: {repr(value)} (type: {type(value)})")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        debug_dbf(sys.argv[1])
    else:
        debug_dbf("117.DBF")