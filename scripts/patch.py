#!/usr/bin/env python3
# ==============================================================================
# HyperOS FCM Notification Fix - Automated Patcher & Packager CLI
# ==============================================================================
import os
import sys
import shutil
import zipfile
import argparse
import subprocess
import urllib.request
import urllib.parse
import re
import hashlib

def calculate_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()

def download_file(url, output_path):
    print(f'[*] Processing URL: {url}')
    target_url = url.strip()

    # 1. Pixeldrain resolver
    pd_match = re.search(r'pixeldrain\.com/u/([a-zA-Z0-9_-]+)', target_url)
    if pd_match:
        file_id = pd_match.group(1)
        target_url = f'https://pixeldrain.com/api/file/{file_id}'
        print(f'    -> Converted Pixeldrain URL to direct API: {target_url}')

    # 2. GitHub Blob resolver
    gh_match = re.search(r'github\.com/([^/]+)/([^/]+)/blob/(.+)', target_url)
    if gh_match:
        user, repo, branch_path = gh_match.group(1), gh_match.group(2), gh_match.group(3)
        target_url = f'https://raw.githubusercontent.com/{user}/{repo}/{branch_path}'
        print(f'    -> Converted GitHub blob URL to raw: {target_url}')

    # 3. Dropbox resolver
    if 'dropbox.com' in target_url:
        if 'dl=0' in target_url:
            target_url = target_url.replace('dl=0', 'dl=1')
        elif '?dl=1' not in target_url and '&dl=1' not in target_url:
            target_url += '?dl=1' if '?' not in target_url else '&dl=1'
        print(f'    -> Converted Dropbox URL to direct download: {target_url}')

    # 4. MediaFire resolver
    if 'mediafire.com/file/' in target_url:
        try:
            mf_req = urllib.request.Request(target_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(mf_req) as mf_resp:
                mf_html = mf_resp.read().decode('utf-8', errors='ignore')
                mf_link = re.search(r'href="(https?://download\d+\.mediafire\.com/[^"]+)"', mf_html)
                if mf_link:
                    target_url = mf_link.group(1)
                    print(f'    -> Extracted MediaFire direct link: {target_url}')
        except Exception as e:
            print(f'    -> MediaFire direct link parse notice: {e}')

    # 5. Google Drive resolver
    gd_match = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([a-zA-Z0-9_-]+)', target_url)
    if gd_match:
        file_id = gd_match.group(1)
        direct_url = f'https://drive.google.com/uc?export=download&id={file_id}'
        req = urllib.request.Request(direct_url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req) as resp:
                content = resp.read()
                if b'confirm=' in content or b'download_warning' in content:
                    token_match = re.search(r'confirm=([0-9A-Za-z_]+)', content.decode('utf-8', errors='ignore'))
                    if token_match:
                        confirm_url = f'https://drive.google.com/uc?export=download&id={file_id}&confirm={token_match.group(1)}'
                        with urllib.request.urlopen(urllib.request.Request(confirm_url, headers={'User-Agent': 'Mozilla/5.0'})) as resp2:
                            with open(output_path, 'wb') as out_f:
                                out_f.write(resp2.read())
                        print(f'[+] Downloaded Google Drive file to: {output_path}')
                        verify_downloaded_jar(output_path)
                        return
                with open(output_path, 'wb') as out_f:
                    out_f.write(content)
            print(f'[+] Downloaded Google Drive file to: {output_path}')
            verify_downloaded_jar(output_path)
            return
        except Exception as e:
            print(f'[!] Google Drive download notice: {e}')

    # 6. Standard direct stream download with chunking & progress
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*'
    }
    
    # Optional Pixeldrain API Key
    pdk = os.environ.get('PIXELDRAIN_API_KEY', '')
    if 'pixeldrain.com' in target_url and pdk:
        import base64
        auth = base64.b64encode(f':{pdk}'.encode('utf-8')).decode('utf-8')
        headers['Authorization'] = f'Basic {auth}'

    req = urllib.request.Request(target_url, headers=headers)
    try:
        with urllib.request.urlopen(req) as response, open(output_path, 'wb') as out_file:
            total_size = response.getheader('Content-Length')
            if total_size:
                total_size = int(total_size)
            downloaded = 0
            block_size = 65536
            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break
                downloaded += len(buffer)
                out_file.write(buffer)
                if total_size:
                    percent = downloaded * 100 / total_size
                    sys.stdout.write(f'\r    -> [{percent:5.1f}%] {downloaded // (1024*1024):3d}MB / {total_size // (1024*1024):3d}MB')
                    sys.stdout.flush()
        print(f'\n[+] Download finished: {output_path} ({os.path.getsize(output_path)} bytes)')
        verify_downloaded_jar(output_path)
        return
    except urllib.error.HTTPError as e:
        err_body = ''
        try:
            err_body = e.read().decode('utf-8', errors='ignore')
        except:
            pass

        if e.code == 403 and ('pixeldrain' in target_url or 'file_rate_limited_captcha_required' in err_body or 'hotlinking' in err_body):
            print('\n' + '!' * 65)
            print('[!] PIXELDRAIN HOTLINKING / RATE-LIMIT BLOCKED:')
            print('    Pixeldrain has rate-limited this free file for automated downloads.')
            print('    Hotlinking is blocked on Pixeldrain once bandwidth limit is reached.')
            print('    ')
            print('    RECOMMENDED 100% FREE ALTERNATIVES (No CAPTCHA, Instant):')
            print('    1. Catbox / Litterbox : https://catbox.moe (Max 1GB, Direct link)')
            print('    2. Google Drive       : Anyone with the link can view')
            print('    3. Dropbox            : https://www.dropbox.com')
            print('    4. MediaFire          : https://www.mediafire.com')
            print('    5. GitHub Repository  : Place files directly in input/ folder')
            print('!' * 65 + '\n')
            sys.exit(f'[!] ERROR: Pixeldrain returned HTTP 403 (Rate-limited / Captcha required). Use Catbox.moe, GDrive, or Dropbox instead.')

        # Attempt curl fallback
        if shutil.which('curl'):
            print(f'[*] urllib failed ({e}), attempting curl fallback...')
            res = subprocess.run(['curl', '-sL', '--fail', '-A', 'Mozilla/5.0', '-o', output_path, target_url])
            if res.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 100000:
                print(f'[+] Downloaded via curl: {output_path} ({os.path.getsize(output_path)} bytes)')
                verify_downloaded_jar(output_path)
                return

        sys.exit(f'[!] ERROR: Failed to download from {url} (HTTP {e.code}: {e.reason})')
    except Exception as e:
        sys.exit(f'[!] ERROR: Network failure while downloading {url}: {e}')

def verify_downloaded_jar(filepath):
    sz = os.path.getsize(filepath)
    if sz < 100000:
        with open(filepath, 'rb') as f:
            head = f.read(1024)
        if b'<html' in head.lower() or b'<!doctype' in head.lower():
            sys.exit(f'[!] ERROR: The downloaded file at {filepath} is an HTML page ({sz} bytes), not a binary JAR file. Please ensure you provide a direct download link or file URL.')
        sys.exit(f'[!] ERROR: Downloaded file {filepath} is too small ({sz} bytes). Expected an Android framework JAR (> 1MB).')
    
    with open(filepath, 'rb') as f:
        magic = f.read(4)
    if magic != b'PK\x03\x04' and magic != b'dex\n':
        print(f'[!] Warning: File {filepath} does not have standard ZIP magic header (magic: {magic}).')

def resolve_target_file(arg_val, default_name, input_dir, staging_dir):
    if not arg_val:
        candidate = os.path.join(input_dir, default_name)
        if os.path.exists(candidate):
            print(f'[*] Found local input: {candidate}')
            return candidate
        else:
            clean_name = default_name.replace('.jar', '')
            sys.exit(f'[!] ERROR: Missing {default_name}. Provide --{clean_name} URL or place it in {input_dir}/')

    if arg_val.startswith('http://') or arg_val.startswith('https://'):
        target_path = os.path.join(staging_dir, default_name)
        download_file(arg_val, target_path)
        return target_path
    else:
        if os.path.exists(arg_val):
            return os.path.abspath(arg_val)
        else:
            sys.exit(f'[!] ERROR: Specified file does not exist: {arg_val}')

def main():
    parser = argparse.ArgumentParser(description='HyperOS FCM Notification Fix Automated Patcher & Packager')
    parser.add_argument('--services', help='Path or URL for services.jar', default='')
    parser.add_argument('--miui-services', help='Path or URL for miui-services.jar', default='')
    parser.add_argument('--sdk', help='Android SDK API Level (default: 36)', default='36')
    parser.add_argument('--os', help='Target OS (hyperos | miui14) (default: hyperos)', default='hyperos')
    parser.add_argument('--region', help='Target Region (cn | global) (default: cn)', default='cn')
    parser.add_argument('--module-version', help='Module version (default: v1.2)', default='v1.2')
    parser.add_argument('--out-dir', help='Output directory (default: output)', default='output')
    parser.add_argument('--staging-dir', help='Temporary staging directory (default: staging)', default='staging')
    parser.add_argument('--tools-dir', help='Tools directory (default: tools)', default='tools')
    parser.add_argument('--template-dir', help='Module template directory (default: template)', default='template')
    args = parser.parse_args()

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    tools_dir = os.path.abspath(os.path.join(root_dir, args.tools_dir))
    template_dir = os.path.abspath(os.path.join(root_dir, args.template_dir))
    input_dir = os.path.abspath(os.path.join(root_dir, 'input'))
    out_dir = os.path.abspath(os.path.join(root_dir, args.out_dir))
    staging_dir = os.path.abspath(os.path.join(root_dir, args.staging_dir))

    os.makedirs(staging_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    print('=' * 60)
    print('   HyperOS FCM Notification Fix - Automated Patcher')
    print('=' * 60)
    print(f'[*] Profile: OS={args.os}, Region={args.region}, SDK={args.sdk}')
    print(f'[*] Staging Directory: {staging_dir}')
    print(f'[*] Output Directory:  {out_dir}')

    services_path = resolve_target_file(args.services, 'services.jar', input_dir, staging_dir)
    miui_services_path = resolve_target_file(args.miui_services, 'miui-services.jar', input_dir, staging_dir)

    print(f'[*] services.jar size:      {os.path.getsize(services_path)} bytes')
    print(f'[*] miui-services.jar size: {os.path.getsize(miui_services_path)} bytes')

    patcher_jvm = os.path.join(tools_dir, 'patcher-jvm.jar')
    patcher_dex = os.path.join(tools_dir, 'patcher.jar')

    if not os.path.exists(patcher_jvm):
        sys.exit(f'[!] ERROR: Patcher JVM jar not found at {patcher_jvm}')
    if not os.path.exists(patcher_dex):
        sys.exit(f'[!] ERROR: Patcher DEX jar not found at {patcher_dex}')

    patch_out_dir = os.path.join(staging_dir, 'patched')
    os.makedirs(patch_out_dir, exist_ok=True)

    cmd = [
        'java',
        '-XX:+IgnoreUnrecognizedVMOptions',
        '-noverify',
        '-cp', patcher_jvm,
        'com.hyperos.fcm.patcher.Main',
        '--services', services_path,
        '--miui-services', miui_services_path,
        '--patcher', patcher_dex,
        '--out-dir', patch_out_dir,
        '--sdk', str(args.sdk),
        '--os', str(args.os),
        '--region', str(args.region)
    ]

    print('\n[*] Launching Transactional Bytecode Patcher...')
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(f'[!] Bytecode patcher failed with exit code {res.returncode}')

    patched_services = os.path.join(patch_out_dir, 'services.jar')
    patched_miui = os.path.join(patch_out_dir, 'miui-services.jar')

    if not os.path.exists(patched_services) or not os.path.exists(patched_miui):
        sys.exit('[!] ERROR: Patched jar output files were not found!')

    print('\n[+] Patch execution successful! Verifying files...')
    print(f'    - Patched services.jar:      {os.path.getsize(patched_services)} bytes (SHA256: {calculate_sha256(patched_services)[:12]}...)')
    print(f'    - Patched miui-services.jar: {os.path.getsize(patched_miui)} bytes (SHA256: {calculate_sha256(patched_miui)[:12]}...)')

    jars_zip_name = 'patched-framework-jars.zip'
    jars_zip_path = os.path.join(out_dir, jars_zip_name)
    with zipfile.ZipFile(jars_zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.write(patched_services, 'services.jar')
        z.write(patched_miui, 'miui-services.jar')
    print(f'[+] Created standalone jars bundle: {jars_zip_path}')

    module_staging = os.path.join(staging_dir, 'module_build')
    if os.path.exists(module_staging):
        shutil.rmtree(module_staging)
    shutil.copytree(template_dir, module_staging)

    mod_sys_fw = os.path.join(module_staging, 'system', 'framework')
    mod_sys_ext_fw = os.path.join(module_staging, 'system', 'system_ext', 'framework')
    os.makedirs(mod_sys_fw, exist_ok=True)
    os.makedirs(mod_sys_ext_fw, exist_ok=True)

    shutil.copy2(patched_services, os.path.join(mod_sys_fw, 'services.jar'))
    shutil.copy2(patched_miui, os.path.join(mod_sys_ext_fw, 'miui-services.jar'))
    shutil.copy2(patched_miui, os.path.join(mod_sys_fw, 'miui-services.jar'))

    mod_tools = os.path.join(module_staging, 'tools')
    os.makedirs(mod_tools, exist_ok=True)
    if os.path.exists(os.path.join(tools_dir, 'patcher')):
        shutil.copy2(os.path.join(tools_dir, 'patcher'), os.path.join(mod_tools, 'patcher'))
    if os.path.exists(os.path.join(tools_dir, 'patcher.jar')):
        shutil.copy2(os.path.join(tools_dir, 'patcher.jar'), os.path.join(mod_tools, 'patcher.jar'))

    prop_path = os.path.join(module_staging, 'module.prop')
    if os.path.exists(prop_path):
        with open(prop_path, 'r', encoding='utf-8') as f:
            prop_lines = f.readlines()
        with open(prop_path, 'w', encoding='utf-8', newline='\n') as f:
            for line in prop_lines:
                if line.startswith('version='):
                    f.write(f'version={args.module_version} (Pre-Patched)\n')
                elif line.startswith('description='):
                    f.write(f'description=Pre-Patched Google FCM push fix for HyperOS ({args.os.upper()} {args.region.upper()} SDK {args.sdk}). 100% Native, 0 Daemons.\n')
                else:
                    f.write(line)

    mod_zip_filename = f'HyperOS-FCM-Fix-Patched-{args.module_version}.zip'
    mod_zip_path = os.path.join(out_dir, mod_zip_filename)
    with zipfile.ZipFile(mod_zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(module_staging):
            for file in files:
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, module_staging)
                rel_zip_path = rel_path.replace(os.path.sep, '/')
                z.write(abs_path, rel_zip_path)

    latest_zip_path = os.path.join(out_dir, 'HyperOS-FCM-Fix-Patched-latest.zip')
    shutil.copy2(mod_zip_path, latest_zip_path)

    print('\n' + '=' * 60)
    print('   BUILD & PACKAGING COMPLETED SUCCESSFULLY')
    print('=' * 60)
    print(f'[+] Flashable Magisk/KernelSU Module: {mod_zip_path}')
    print(f'[+] Standalone Patched Jars:          {jars_zip_path}')
    print(f'[+] Module Size:                      {os.path.getsize(mod_zip_path) // 1024} KB')
    print(f'[+] SHA256:                           {calculate_sha256(mod_zip_path)}')
    print('=' * 60)

if __name__ == '__main__':
    main()
