#!/usr/bin/env python3
"""
CLI script to securely create the first Super Admin account.
Usage:
    python create_super_admin.py
or
    python create_super_admin.py --email admin@examcompass.edu --name "Super Administrator" --password "YourStrongPassword"
"""
import sys
import argparse
import getpass
from app import create_app
from app.services.auth_service import create_super_admin
from app.db import init_db

def main():
    parser = argparse.ArgumentParser(description="Initialize Super Admin account for Exam Compass.")
    parser.add_argument("--email", help="Super Admin email address")
    parser.add_argument("--name", help="Super Admin full name")
    parser.add_argument("--password", help="Super Admin password (or leave empty to be prompted securely)")

    args = parser.parse_args()

    app = create_app('development')
    with app.app_context():
        # Ensure database tables exist
        init_db(app)

        email = args.email
        name = args.name
        password = args.password

        if not email:
            print("--- Exam Compass Super Admin Setup ---")
            email = input("Enter Super Admin Email: ").strip()

        if not name:
            name = input("Enter Super Admin Full Name: ").strip()

        if not password:
            while True:
                p1 = getpass.getpass("Enter Super Admin Password (min 8 characters): ")
                p2 = getpass.getpass("Confirm Super Admin Password: ")
                if p1 != p2:
                    print("❌ Passwords do not match. Please try again.\n")
                    continue
                if len(p1) < 8:
                    print("❌ Password must be at least 8 characters long.\n")
                    continue
                password = p1
                break

        success, message = create_super_admin(email, password, name)
        if success:
            print(f"\n🎉 {message}")
            print(f"You can now log in securely at /admin/login using: {email}")
        else:
            print(f"\n❌ Error: {message}")
            sys.exit(1)

if __name__ == '__main__':
    main()
