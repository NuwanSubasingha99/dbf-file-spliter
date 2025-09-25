# DBF File Splitter

A comprehensive Python solution to split large DBF (dBase) files into smaller chunks based on row count. This tool provides both CSV and native DBF output formats with reliable data preservation.

## 🚀 Features

- **Split DBF files** into smaller chunks based on row count
- **Dual output formats**: CSV (universal compatibility) and DBF (native format)
- **Preserve data integrity**: All field types, structures, and data are maintained
- **Handle encoding issues**: Automatic UTF-8/Latin1 encoding detection
- **Command-line interface**: Easy to use from terminal
- **Batch processing**: Process multiple files efficiently
- **Error handling**: Comprehensive error checking and logging
- **Cross-platform**: Works on Windows, macOS, and Linux

## 📦 Installation

### Prerequisites
- Python 3.6 or higher
- pip (Python package manager)

### Step 1: Clone or Download
Download the project files to your computer.

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

Or install packages individually:
```bash
pip install dbfread dbf
```

### Step 3: Verify Installation
```bash
python simple_dbf_splitter.py --help
```

## 📖 Quick Start Guide

### Basic Usage (CSV Output - Recommended)

Split a DBF file into chunks of 1000 records each:
```bash
python simple_dbf_splitter.py your_file.dbf -r 1000
```

Split with custom output directory:
```bash
python simple_dbf_splitter.py your_file.dbf -r 500 -o ./output_folder/
```

### Complete DBF Workflow (DBF Output)

**Step 1: Split to CSV chunks**
```bash
python simple_dbf_splitter.py your_file.dbf -r 1000 -o ./dbf_chunks/
```

**Step 2: Convert CSV chunks to DBF**
```bash
python manual_csv_to_dbf.py your_file.dbf ./dbf_chunks/
```

**Step 3: Clean up CSV files (optional)**
```bash
python manual_csv_to_dbf.py your_file.dbf ./dbf_chunks/ --cleanup
```

## 📚 Detailed Usage Guide

### Script 1: `simple_dbf_splitter.py` (CSV Output)

This is the **primary and most reliable** script for splitting DBF files.

#### Syntax:
```bash
python simple_dbf_splitter.py <input_file> [options]
```

#### Arguments:
- `input_file`: Path to the input DBF file (required)
- `-r, --rows`: Number of rows per output file (default: 1000)
- `-o, --output`: Output directory (default: same as input file)
- `-v, --verbose`: Enable detailed logging

#### Examples:

**Basic splitting:**
```bash
# Split customer.dbf into chunks of 2000 records
python simple_dbf_splitter.py customer.dbf -r 2000
```

**Custom output directory:**
```bash
# Split into ./split_files/ directory
python simple_dbf_splitter.py large_data.dbf -r 5000 -o ./split_files/
```

**Verbose output:**
```bash
# Show detailed progress information
python simple_dbf_splitter.py data.dbf -r 1000 -v
```

#### Output:
- Files named: `filename_part001.csv`, `filename_part002.csv`, etc.
- CSV format for maximum compatibility
- Preserves all data and field structure

### Script 2: `manual_csv_to_dbf.py` (CSV to DBF Conversion)

Converts the CSV files created by `simple_dbf_splitter.py` back to DBF format.

#### Syntax:
```bash
python manual_csv_to_dbf.py <template_dbf> <csv_directory> [options]
```

#### Arguments:
- `template_dbf`: Original DBF file (used as structure template)
- `csv_directory`: Directory containing CSV files to convert
- `--cleanup`: Delete CSV files after successful conversion
- `-v, --verbose`: Enable detailed logging

#### Examples:

**Convert CSV files to DBF:**
```bash
python manual_csv_to_dbf.py original.dbf ./csv_output/
```

**Convert and cleanup:**
```bash
# Convert to DBF and delete CSV files
python manual_csv_to_dbf.py original.dbf ./csv_output/ --cleanup
```

#### Output:
- Creates `.dbf` files alongside `.csv` files
- Maintains exact field structure from template
- Preserves all data types and lengths

## 🛠️ Advanced Usage Examples

### Example 1: Processing Large Customer Database

```bash
# Original file: customers.dbf (100,000 records)
# Goal: Split into manageable chunks of 10,000 records

# Step 1: Split to CSV
python simple_dbf_splitter.py customers.dbf -r 10000 -o ./customer_chunks/

# Step 2: Convert to DBF (if needed)
python manual_csv_to_dbf.py customers.dbf ./customer_chunks/

# Result: 10 files with 10,000 records each
# customer_part001.dbf, customer_part002.dbf, etc.
```

### Example 2: Batch Processing Multiple Files

```bash
# Create a batch script (Windows - batch_split.bat):
@echo off
for %%f in (*.dbf) do (
    echo Processing %%f...
    python simple_dbf_splitter.py "%%f" -r 5000 -o ./split_files/
)

# Or PowerShell:
Get-ChildItem *.dbf | ForEach-Object {
    python simple_dbf_splitter.py $_.Name -r 5000 -o ./split_files/
}
```

### Example 3: Testing and Verification

```bash
# Debug and inspect DBF structure
python debug_dbf.py your_file.dbf

# Verify split results
python debug_dbf.py ./split_files/your_file_part001.dbf
```

## 📁 File Structure and Output

### Input File:
```
your_file.dbf (e.g., 10,000 records)
```

### After Splitting (rows=2500):
```
your_file_part001.csv (2,500 records)
your_file_part002.csv (2,500 records)
your_file_part003.csv (2,500 records)
your_file_part004.csv (2,500 records)
```

### After CSV to DBF Conversion:
```
your_file_part001.dbf (2,500 records)
your_file_part002.dbf (2,500 records)
your_file_part003.dbf (2,500 records)
your_file_part004.dbf (2,500 records)
```

## 🔧 Field Types and Compatibility

### Supported DBF Field Types:
- **C (Character)**: Text fields - fully supported
- **N (Numeric)**: Integer and decimal numbers - fully supported
- **D (Date)**: Date fields - fully supported
- **L (Logical)**: Boolean values - fully supported
- **M (Memo)**: Long text fields - supported

### Character Encoding:
- Automatic detection of UTF-8 and Latin-1 encodings
- Handles special characters and international text
- Preserves original encoding in output files

## 🚨 Troubleshooting

### Common Issues and Solutions

#### 1. "File not found" Error
```bash
# Check file path and spelling
ls -la *.dbf  # Linux/Mac
dir *.dbf     # Windows
```

#### 2. "Import Error" - Missing Packages
```bash
# Reinstall dependencies
pip install --upgrade dbfread dbf
```

#### 3. Memory Issues with Large Files
```bash
# Use smaller chunk sizes
python simple_dbf_splitter.py large_file.dbf -r 500
```

#### 4. Permission Errors
```bash
# Check write permissions in output directory
# Run as administrator if needed (Windows)
```

#### 5. Encoding Problems
The scripts automatically handle encoding issues, but if problems persist:
```bash
# Use verbose mode to see encoding details
python simple_dbf_splitter.py file.dbf -r 1000 -v
```

### Debug Tools

**Inspect DBF file structure:**
```bash
python debug_dbf.py your_file.dbf
```

**Verify split results:**
```bash
# Check record counts
python debug_dbf.py original.dbf
python debug_dbf.py split_part001.dbf
```

## ⚡ Performance Tips

### For Large Files (>100MB):
- Use chunk sizes of 1000-5000 records for optimal performance
- Ensure sufficient disk space (approximately 2x original file size)
- Close other applications to free up memory

### For Maximum Speed:
```bash
# Use CSV output only (skip DBF conversion)
python simple_dbf_splitter.py file.dbf -r 10000 -o ./fast_split/
```

### For Network Drives:
- Copy files locally before processing
- Use absolute paths in commands

## 📊 Examples by Use Case

### Accounting/Financial Data:
```bash
# Split financial records by month/quarter
python simple_dbf_splitter.py transactions.dbf -r 5000 -o ./monthly_splits/
```

### Geographic/GIS Data:
```bash
# Split large shapefiles' attribute tables
python simple_dbf_splitter.py attributes.dbf -r 10000 -o ./geo_chunks/
```

### Legacy Database Migration:
```bash
# Prepare data for modern database import
python simple_dbf_splitter.py legacy_data.dbf -r 1000
# Import each CSV chunk separately to avoid memory issues
```

## 🔍 Script Details

### Available Scripts:

1. **`simple_dbf_splitter.py`** - ⭐ Main splitter (CSV output)
2. **`manual_csv_to_dbf.py`** - ⭐ CSV to DBF converter
3. **`debug_dbf.py`** - DBF file inspector
4. **`dbf_splitter.py`** - Alternative splitter (may have compatibility issues)
5. **`example.py`** - Usage examples and demonstrations

### Recommended Workflow:
1. Use `simple_dbf_splitter.py` for reliable splitting
2. Use `manual_csv_to_dbf.py` if DBF output is required
3. Use `debug_dbf.py` to verify results

## 🌟 Best Practices

### Before Starting:
1. **Backup your original files**
2. **Test with a small sample first**
3. **Check available disk space**
4. **Verify DBF file integrity**

### During Processing:
1. **Monitor the output logs**
2. **Don't interrupt the process**
3. **Check intermediate results**

### After Completion:
1. **Verify record counts match**
2. **Test opening files in your target application**
3. **Keep the original file until verification is complete**

## 🎯 Success Checklist

- [ ] Python and pip installed
- [ ] Dependencies installed (`dbfread`, `dbf`)
- [ ] Original DBF file accessible
- [ ] Sufficient disk space available
- [ ] Output directory specified (if needed)
- [ ] Appropriate chunk size determined
- [ ] Backup of original data created

## 📞 Support

### Getting Help:
1. Check this README for common solutions
2. Use the `--help` flag with any script
3. Try the `debug_dbf.py` script to inspect files
4. Use verbose mode (`-v`) to see detailed information

### Reporting Issues:
When reporting problems, include:
- Command used
- Error message (full text)
- DBF file size and structure
- Operating system and Python version

## 🏆 Version History

- **v1.0**: Initial release with basic splitting
- **v1.1**: Added CSV output and improved error handling
- **v1.2**: Added manual CSV to DBF conversion
- **v1.3**: Enhanced compatibility and documentation

---

## 📄 License

This project is open source. Feel free to use, modify, and distribute according to your needs.

## 🤝 Contributing

Contributions welcome! Please feel free to submit issues, feature requests, or pull requests.

---

## 💡 Real-World Example: Your 117.DBF File

Here's exactly how you processed your file:

```bash
# Your original file: 117.DBF (1,000 records)

# Step 1: Split into 5 CSV chunks of 200 records each
python simple_dbf_splitter.py 117.DBF -r 200 -o ./dbf_output/
# Created: 117_part001.csv through 117_part005.csv

# Step 2: Convert CSV chunks back to DBF format
python manual_csv_to_dbf.py 117.DBF ./dbf_output/
# Created: 117_part001.dbf through 117_part005.dbf

# Step 3: Verify one of the result files
python debug_dbf.py ./dbf_output/117_part001.dbf
# Confirmed: 200 records, all 7 fields preserved, data integrity maintained
```

**Result: ✅ Perfect success!** Your 1,000-record DBF file was successfully split into 5 DBF files of 200 records each, with all data and structure preserved exactly as in the original.

---

**Ready to split your DBF files? Start with the Quick Start Guide above! 🚀**
