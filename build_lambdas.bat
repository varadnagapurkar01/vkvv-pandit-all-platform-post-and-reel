@echo off
REM ============================================================
REM VKVV Lambda Zip Builder
REM Creates correctly structured lambda_1_fixed.zip and lambda_2_fixed.zip
REM lambda_function.py + all deps are at the ROOT of the zip
REM ============================================================

echo.
echo ======================================================
echo  VKVV Lambda Zip Builder
echo ======================================================
echo.

REM ---------- LAMBDA 1 ----------
echo [1/2] Building lambda_1_fixed.zip ...
if exist lambda_1_fixed.zip del lambda_1_fixed.zip

python -c "
import zipfile, os

src_dir = 'lambda_1'
pkg_dir = os.path.join(src_dir, 'package')

with zipfile.ZipFile('lambda_1_fixed.zip', 'w', zipfile.ZIP_DEFLATED) as zf:
    # Add lambda_function.py at root
    zf.write(os.path.join(src_dir, 'lambda_function.py'), 'lambda_function.py')
    print('  + lambda_function.py')
    
    # Add all package contents at root (not inside package/)
    count = 0
    for root, dirs, files in os.walk(pkg_dir):
        # Skip __pycache__ and .exe files (optional — safe to include but wasteful)
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for file in files:
            if file.endswith('.pyc'):
                continue
            full_path = os.path.join(root, file)
            # Strip the 'lambda_1/package/' prefix -> goes to root of zip
            archive_name = os.path.relpath(full_path, pkg_dir)
            zf.write(full_path, archive_name)
            count += 1
    print(f'  + {count} package files added at root')

import os
size_mb = os.path.getsize('lambda_1_fixed.zip') / (1024*1024)
print(f'  Done! lambda_1_fixed.zip = {size_mb:.1f} MB')
"

echo.

REM ---------- LAMBDA 2 ----------
echo [2/2] Building lambda_2_fixed.zip ...
if exist lambda_2_fixed.zip del lambda_2_fixed.zip

python -c "
import zipfile, os

src_dir = 'lambda_2'
pkg_dir = os.path.join(src_dir, 'package')

with zipfile.ZipFile('lambda_2_fixed.zip', 'w', zipfile.ZIP_DEFLATED) as zf:
    # Add lambda_function.py at root
    zf.write(os.path.join(src_dir, 'lambda_function.py'), 'lambda_function.py')
    print('  + lambda_function.py')
    
    # Add all package contents at root
    count = 0
    for root, dirs, files in os.walk(pkg_dir):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for file in files:
            if file.endswith('.pyc'):
                continue
            full_path = os.path.join(root, file)
            archive_name = os.path.relpath(full_path, pkg_dir)
            zf.write(full_path, archive_name)
            count += 1
    print(f'  + {count} package files added at root')

import os
size_mb = os.path.getsize('lambda_2_fixed.zip') / (1024*1024)
print(f'  Done! lambda_2_fixed.zip = {size_mb:.1f} MB')
"

echo.
echo ======================================================
echo  Verifying zip structures...
echo ======================================================

python -c "
import zipfile

for zipname in ['lambda_1_fixed.zip', 'lambda_2_fixed.zip']:
    z = zipfile.ZipFile(zipname)
    names = z.namelist()
    has_handler = 'lambda_function.py' in names
    nested = [n for n in names if n.startswith('lambda_')]
    print(f'{zipname}:')
    print(f'  lambda_function.py at root: {has_handler}')
    print(f'  Nested lambda_X/ entries: {len(nested)} (should be 0)')
    # Show first 5 entries
    print(f'  First 5 entries: {names[:5]}')
    print()
"

echo.
echo ======================================================
echo  DONE! Upload these files to AWS Lambda:
echo    lambda_1_fixed.zip  -> vkvv-lambda-1-drive-to-s3
echo    lambda_2_fixed.zip  -> vkvv-lambda-2-poster
echo ======================================================
echo.
pause
