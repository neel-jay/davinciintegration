#!/usr/bin/env python3
"""
Setup script for DaVinci Resolve MCP Server

This script helps configure Kimi CLI to use the DaVinci Resolve MCP server.
"""

import os
import sys
import platform
from pathlib import Path


def get_kimi_config_path() -> Path:
    """Get the Kimi CLI config file path based on OS"""
    system = platform.system()
    
    if system == "Darwin":  # macOS
        config_dir = Path.home() / ".config" / "kimi-cli"
    elif system == "Windows":
        config_dir = Path.home() / "AppData" / "Roaming" / "kimi-cli"
    else:  # Linux
        config_dir = Path.home() / ".config" / "kimi-cli"
    
    return config_dir / "config.toml"


def get_resolve_script_path():
    """Get the DaVinci Resolve scripting module path based on OS"""
    system = platform.system()
    
    if system == "Darwin":  # macOS
        return "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules"
    elif system == "Windows":
        return os.path.expandvars(r"%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
    else:  # Linux
        return "/opt/resolve/Developer/Scripting/Modules"


def setup_mcp_server():
    """Set up the MCP server configuration"""
    
    print("=" * 60)
    print("DaVinci Resolve MCP Server Setup")
    print("=" * 60)
    
    # Get paths
    current_dir = Path(__file__).parent.absolute()
    mcp_server_path = current_dir / "mcp_server.py"
    config_path = get_kimi_config_path()
    resolve_script_path = get_resolve_script_path()
    
    print(f"\n1. MCP Server Location: {mcp_server_path}")
    print(f"2. Kimi Config Location: {config_path}")
    print(f"3. Resolve Script Path: {resolve_script_path}")
    
    # Check if MCP server exists
    if not mcp_server_path.exists():
        print(f"\n✗ Error: mcp_server.py not found at {mcp_server_path}")
        return False
    
    # Check if Resolve script path exists
    if not os.path.exists(resolve_script_path):
        print(f"\n⚠ Warning: DaVinci Resolve script path not found:")
        print(f"   {resolve_script_path}")
        print(f"\n   Make sure DaVinci Resolve is installed.")
    
    # Generate configuration
    print("\n" + "-" * 60)
    print("Configuration to add to Kimi CLI:")
    print("-" * 60)
    
    config_text = f'''
# DaVinci Resolve MCP Server Configuration
# Add this to your Kimi CLI config file: {config_path}

[mcp.servers.davinci-resolve]
command = "python"
args = ["{mcp_server_path}"]
env = {{ RESOLVE_SCRIPT_API = "{resolve_script_path}" }}
'''
    
    print(config_text)
    
    # Check if config directory exists
    if not config_path.parent.exists():
        print(f"\nCreating config directory: {config_path.parent}")
        config_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write or update config
    print(f"\nTo complete setup, add the above configuration to your Kimi CLI config file.")
    print(f"You can manually edit: {config_path}")
    
    # Offer to write config
    response = input("\nWould you like to automatically update the config file? (y/n): ").lower()
    
    if response == 'y':
        try:
            # Read existing config if it exists
            existing_config = ""
            if config_path.exists():
                existing_config = config_path.read_text()
                # Check if already configured
                if "davinci-resolve" in existing_config:
                    print("\n⚠ MCP server already configured in config file.")
                    overwrite = input("   Overwrite? (y/n): ").lower()
                    if overwrite != 'y':
                        print("   Setup cancelled.")
                        return False
            
            # Append new configuration
            with open(config_path, 'a') as f:
                if existing_config and not existing_config.endswith('\n'):
                    f.write('\n')
                f.write(config_text)
            
            print(f"\n✓ Configuration added to: {config_path}")
            
        except Exception as e:
            print(f"\n✗ Error writing config: {e}")
            return False
    
    print("\n" + "=" * 60)
    print("Setup Instructions:")
    print("=" * 60)
    print("""
1. Make sure DaVinci Resolve is installed and running
2. Enable scripting in Resolve:
   - Go to Preferences → General → External Scripting Using
   - Set it to "Local"
3. Restart Kimi CLI if it's running
4. Test the integration:
   kimi "Create a new project called Test Project"

Troubleshooting:
- If connection fails, ensure Resolve is running before using commands
- Check that the Python version matches Resolve's embedded Python
- On macOS, grant automation permissions in System Preferences

For more help, see the README.md file.
""")
    
    return True


def verify_installation():
    """Verify that the installation is working"""
    
    print("\n" + "=" * 60)
    print("Verifying Installation")
    print("=" * 60)
    
    # Check Python version
    print(f"\n1. Python Version: {sys.version}")
    
    # Check if required modules are importable
    print("\n2. Checking required packages:")
    required_packages = ['mcp']
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"   ✓ {package}")
        except ImportError:
            print(f"   ✗ {package} - Install with: pip install {package}")
    
    # Check DaVinci Resolve connection
    print("\n3. Checking DaVinci Resolve connection:")
    try:
        sys.path.insert(0, get_resolve_script_path())
        import DaVinciResolveScript as dvr
        resolve = dvr.scriptapp("Resolve")
        if resolve:
            print(f"   ✓ Connected to {resolve.GetProductName()}")
            print(f"   Version: {resolve.GetVersionString()}")
        else:
            print("   ✗ Resolve not running or scripting not enabled")
    except ImportError:
        print("   ✗ DaVinciResolveScript module not found")
        print("      Make sure DaVinci Resolve is installed")
    except Exception as e:
        print(f"   ✗ Error connecting to Resolve: {e}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Setup DaVinci Resolve MCP Server")
    parser.add_argument('--verify', action='store_true', help='Verify installation')
    
    args = parser.parse_args()
    
    if args.verify:
        verify_installation()
    else:
        setup_mcp_server()
        verify = input("\nWould you like to verify the installation? (y/n): ").lower()
        if verify == 'y':
            verify_installation()
