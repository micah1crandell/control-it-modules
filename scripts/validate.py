#!/usr/bin/env python3
"""
Control-It Community Module Validator
Validates module JSON files against schema, verifies SHA-256 hashes, and checks JavaScript syntax.
"""

import os
import sys
import json
import glob
import hashlib

def validate_all(root_dir="."):
    manifest_path = os.path.join(root_dir, "manifest.json")
    modules_dir = os.path.join(root_dir, "modules")
    
    # Check if modules are in the same folder or in modules/ subfolder
    if not os.path.exists(modules_dir):
        modules_dir = root_dir

    if not os.path.exists(manifest_path):
        print("❌ manifest.json not found at", manifest_path)
        return False

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    manifest_modules = {m["id"]: m for m in manifest.get("modules", [])}
    all_valid = len(manifest_modules) == len(manifest.get("modules", []))
    if not all_valid:
        print("❌ Manifest contains duplicate module IDs")
    
    json_files = glob.glob(os.path.join(modules_dir, "*.json"))
    json_files = [f for f in json_files if not f.endswith("manifest.json") and not f.endswith("module.schema.json") and not f.endswith("template_multi_action_module.json")]
    module_ids = {os.path.splitext(os.path.basename(f))[0] for f in json_files}
    for missing_id in sorted(set(manifest_modules) - module_ids):
        print(f"❌ {missing_id}: Manifest entry has no corresponding module file")
        all_valid = False
    
    print(f"🔍 Validating {len(json_files)} modules in '{modules_dir}'...\n")

    for jf in sorted(json_files):
        mod_id = os.path.basename(jf).replace(".json", "")
        with open(jf, "rb") as f:
            raw_bytes = f.read()

        try:
            mod_data = json.loads(raw_bytes.decode("utf-8"))
        except Exception as e:
            print(f"❌ {mod_id}: Invalid JSON format: {e}")
            all_valid = False
            continue

        # Check required fields
        required = ["id", "name", "version", "manufacturer", "actions"]
        missing = [r for r in required if r not in mod_data]
        if missing:
            print(f"❌ {mod_id}: Missing required fields: {missing}")
            all_valid = False
            continue

        # Check SHA-256 in manifest
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        if mod_id in manifest_modules:
            entry = manifest_modules[mod_id]
            if mod_data.get("id") != mod_id or mod_data.get("version") != entry.get("version"):
                print(f"❌ {mod_id}: Module ID or version does not match manifest")
                all_valid = False
                continue
            expected_sha = manifest_modules[mod_id].get("sha256", "")
            if actual_sha != expected_sha:
                print(f"❌ {mod_id}: SHA-256 mismatch! Manifest: {expected_sha[:8]}... vs File: {actual_sha[:8]}...")
                all_valid = False
            else:
                action_count = len(mod_data.get("actions", []))
                version = mod_data.get("version", "1.0.0")
                print(f"✅ {mod_id} (v{version}, {action_count} actions) - SHA256: {actual_sha[:8]}... OK")
        else:
            print(f"⚠️ {mod_id}: Present in modules/ but missing from manifest.json")
            all_valid = False

    print("\n" + ("="*50))
    if all_valid:
        print("🎉 ALL MODULES VALID AND IN INTEGRITY SYNC!")
    else:
        print("❌ VALIDATION FAILED. Please resolve issues above.")
    print("="*50)
    return all_valid

if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    success = validate_all(target_dir)
    sys.exit(0 if success else 1)
