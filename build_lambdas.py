"""
VKVV Lambda Zip Builder
Creates correctly-structured lambda_1_fixed.zip and lambda_2_fixed.zip.
lambda_function.py + all dependencies are placed at the ROOT of the zip.
"""

import zipfile
import os
import sys

def build_zip(lambda_dir, output_zip):
    pkg_dir = os.path.join(lambda_dir, 'package')
    handler_src = os.path.join(lambda_dir, 'lambda_function.py')

    if not os.path.exists(handler_src):
        print(f"  ERROR: {handler_src} not found!")
        return False

    if not os.path.exists(pkg_dir):
        if os.path.exists(output_zip):
            print(f"  Updating lambda_function.py in existing {output_zip}...")
            temp_zip = output_zip + '.temp'
            with zipfile.ZipFile(output_zip, 'r') as zin, zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as zout:
                zout.write(handler_src, 'lambda_function.py')
                for item in zin.infolist():
                    if item.filename != 'lambda_function.py':
                        zout.writestr(item, zin.read(item.filename))
            os.replace(temp_zip, output_zip)
            size_mb = os.path.getsize(output_zip) / (1024 * 1024)
            print(f"  [OK] {output_zip} updated ({size_mb:.1f} MB)")
            return True
        else:
            print(f"  ERROR: {pkg_dir} not found and {output_zip} does not exist!")
            return False

    if os.path.exists(output_zip):
        os.remove(output_zip)
        print(f"  Removed old {output_zip}")

    with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        # 1. lambda_function.py goes to the ROOT of the zip
        zf.write(handler_src, 'lambda_function.py')
        print(f"  + lambda_function.py  [ROOT]")

        # 2. All package contents go to the ROOT of the zip (not inside package/)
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

    size_mb = os.path.getsize(output_zip) / (1024 * 1024)
    print(f"  + {count} package files added at root")
    print(f"  [OK] {output_zip} created ({size_mb:.1f} MB)")
    return True


def verify_zip(zip_path):
    z = zipfile.ZipFile(zip_path)
    names = z.namelist()
    has_handler = 'lambda_function.py' in names
    nested = [n for n in names if n.startswith('lambda_1/') or n.startswith('lambda_2/')]
    top_dirs = sorted(set(n.split('/')[0] for n in names if '/' in n))

    print(f"\n  Verification for {zip_path}:")
    print(f"    lambda_function.py at root: {'YES' if has_handler else 'NO - BROKEN'}")
    print(f"    Nested lambda_X/ paths: {str(len(nested)) + ' found - BROKEN' if nested else 'None (correct)'}")
    print(f"    Top-level dirs: {top_dirs[:8]}{'...' if len(top_dirs) > 8 else ''}")
    return has_handler and not nested


if __name__ == '__main__':
    print("=" * 60)
    print("  VKVV Lambda Zip Builder")
    print("=" * 60)

    print("\n[1/2] Building lambda_1_fixed.zip ...")
    ok1 = build_zip('lambda_1', 'lambda_1_fixed.zip')

    print("\n[2/2] Building lambda_2_fixed.zip ...")
    ok2 = build_zip('lambda_2', 'lambda_2_fixed.zip')

    print("\n" + "=" * 60)
    print("  Verifying zip structures...")
    print("=" * 60)
    v1 = verify_zip('lambda_1_fixed.zip') if ok1 else False
    v2 = verify_zip('lambda_2_fixed.zip') if ok2 else False

    print("\n" + "=" * 60)
    if v1 and v2:
        print("  BOTH ZIPS READY TO UPLOAD!")
        print()
        print("  Upload to AWS Lambda:")
        print("    lambda_1_fixed.zip  ->  vkvv-lambda-1-drive-to-s3")
        print("    lambda_2_fixed.zip  ->  vkvv-lambda-2-poster")
    else:
        print("  One or more zips have issues. Check errors above.")
    print("=" * 60)
    sys.exit(0 if (v1 and v2) else 1)
