import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext, Toplevel
import subprocess
import sys
import os
import threading

class VenvManagerApp:
    def show_thony_help(self):
        help_window = Toplevel(self.root)
        help_window.title("How to Use This Venv in Thonny")
        help_window.geometry("660x680")
        help_window.resizable(True, True)
        help_window.configure(bg="#212121")
        help_window.transient(self.root)
        help_window.grab_set()
        container = ttk.Frame(help_window)
        container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        ttk.Label(container, text="Using Your Virtual Environment in Thonny",
                  font=("Helvetica", 14, "bold")).pack(anchor=tk.W, pady=(0, 15))
        text_frame = ttk.Frame(container)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        instructions_text = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=("Consolas", 11),
            bg="#2b2b2b",
            fg="#e0e0e0",
            relief=tk.FLAT,
            padx=12,
            pady=12
        )
        instructions_text.pack(fill=tk.BOTH, expand=True)
        instructions = """
To use the virtual environment created or opened here in Thonny:
1. Open Thonny (install from thonny.org if needed).
2. Go to: Tools → Options → Interpreter tab
3. Choose: "Alternative Python 3 interpreter or virtual environment"
4. Click the "..." button and browse to:
   • On Windows:
     your_venv_folder\\Scripts\\python.exe
   • On macOS/Linux:
     your_venv_folder/bin/python
5. Select the python executable and click OK.
6. Thonny will restart with your virtual environment active.
   All packages you install here will now be available in Thonny!
Tip: You can verify it worked — the interpreter path at the bottom
of Thonny should show your venv folder.
        """.strip()
        instructions_text.insert(tk.END, instructions)
        instructions_text.config(state=tk.DISABLED)
        close_button = ttk.Button(container, text="Close", command=help_window.destroy)
        close_button.pack(pady=8)

    def browse_location(self):
        directory = filedialog.askdirectory(title="Select Directory to Create Venv In")
        if directory:
            self.location_entry.delete(0, tk.END)
            self.location_entry.insert(0, directory)

    def start_create_venv(self):
        name = self.venv_name_entry.get().strip()
        parent_dir = self.location_entry.get().strip()
        if not name:
            messagebox.showerror("Error", "Please enter a venv name!")
            return
        if not parent_dir or not os.path.isdir(parent_dir):
            messagebox.showerror("Error", "Please select a valid directory!")
            return
        venv_path = os.path.join(parent_dir, name)
        if os.path.exists(venv_path):
            messagebox.showerror("Error", f"Folder already exists:\n{venv_path}")
            return
        self.create_btn.config(state='disabled')
        self.log(f"Creating virtual environment:\n{venv_path}", "#a0d0ff")
        threading.Thread(target=self.create_venv, args=(venv_path,), daemon=True).start()

    def create_venv(self, venv_path):
        try:
            process = subprocess.Popen(
                [sys.executable, "-m", "venv", venv_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            for line in process.stdout:
                self.root.after(0, self.log_line, line.rstrip())
            process.wait()
            success = process.returncode == 0
            msg = f"Virtual environment created successfully:\n{venv_path}" if success else "Failed to create venv."
        except Exception as e:
            success = False
            msg = f"Error: {str(e)}"
        self.root.after(0, self.finalize_venv_action, success, msg, venv_path)

    def open_venv(self):
        directory = filedialog.askdirectory(title="Select Virtual Environment Folder")
        if not directory:
            return

        subdir = "Scripts" if sys.platform == "win32" else "bin"
        python_exe = os.path.join(directory, subdir, "python" + (".exe" if sys.platform == "win32" else ""))
        pip_exe = os.path.join(directory, subdir, "pip" + (".exe" if sys.platform == "win32" else ""))

        if not (os.path.isfile(python_exe) and os.path.isfile(pip_exe)):
            messagebox.showerror(
                "Invalid Folder",
                "This does not appear to be a valid virtual environment.\n\n"
                f"Expected files not found:\n"
                f"• {python_exe}\n"
                f"• {pip_exe}\n\n"
                "Tip: Select the actual venv folder (e.g., 'myproject-env'), "
                "not the parent directory."
            )
            return

        msg = f"Switched to virtual environment:\n{directory}" if self.current_venv else f"Opened virtual environment:\n{directory}"
        self.root.after(0, self.finalize_venv_action, True, msg, directory)

    def close_current_venv(self):
        if self.current_venv is None:
            messagebox.showinfo("Info", "No virtual environment is currently open.")
            return
        old_path = self.current_venv
        self.current_venv = None
        self.current_venv_label.config(text="None")
        self.log(f"Closed virtual environment:\n{old_path}", "#ffaa66")
        self.update_button_states()

    def start_install_package(self):
        if not self.current_venv:
            messagebox.showerror("Error", "No virtual environment selected!")
            return
        package = self.package_entry.get().strip()
        if not package:
            messagebox.showerror("Error", "Please enter a package name!")
            return
        self.install_btn.config(state='disabled')
        self.uninstall_btn.config(state='disabled')
        self.log(f"Installing '{package}'...", "#a0d0ff")
        threading.Thread(target=self.run_pip_command, args=("install", [package]), daemon=True).start()

    def start_uninstall_package(self):
        if not self.current_venv:
            messagebox.showerror("Error", "No virtual environment selected!")
            return
        package = self.package_entry.get().strip()
        if not package:
            messagebox.showerror("Error", "Please enter a package name to uninstall!")
            return
        if not messagebox.askyesno("Confirm Uninstall", f"Are you sure you want to uninstall '{package}'?"):
            return
        self.install_btn.config(state='disabled')
        self.uninstall_btn.config(state='disabled')
        self.log(f"Uninstalling '{package}'...", "#ffaa66")
        threading.Thread(target=self.run_pip_command, args=("uninstall", ["-y", package]), daemon=True).start()

    def run_pip_command(self, command, args):
        pip_path = os.path.join(self.current_venv,
                                "Scripts" if sys.platform == "win32" else "bin",
                                "pip" + (".exe" if sys.platform == "win32" else ""))
        if not os.path.isfile(pip_path):
            self.root.after(0, self.log, "pip executable not found in venv.", "#ff8888")
            self.root.after(0, self.enable_install_buttons)
            return

        full_cmd = [pip_path, command] + args
        try:
            process = subprocess.Popen(
                full_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            for line in process.stdout:
                self.root.after(0, self.log_line, line.rstrip())
            process.wait()
            success = process.returncode == 0
            color = "#88ff88" if success else "#ff8888"
            status = "Success" if success else "Failed"
            self.root.after(0, self.log, f"{command.capitalize()} {status.lower()}!", color)
        except Exception as e:
            self.root.after(0, self.log, f"Error: {str(e)}", "#ff8888")
        finally:
            self.root.after(0, self.enable_install_buttons)

    def enable_install_buttons(self):
        self.install_btn.config(state='normal' if self.current_venv else 'disabled')
        self.uninstall_btn.config(state='normal' if self.current_venv else 'disabled')

    def run_custom_command(self, event=None):
        if not self.current_venv:
            messagebox.showerror("Error", "No virtual environment open!")
            return
        cmd = self.custom_cmd_entry.get().strip()
        if not cmd:
            return
        self.custom_cmd_entry.delete(0, tk.END)
        parts = cmd.split()
        if not parts:
            return

        executable = parts[0].lower()
        args = parts[1:]

        if executable in ("pip", "python", "python3"):
            base_path = os.path.join(self.current_venv,
                                     "Scripts" if sys.platform == "win32" else "bin")
            exe_name = executable + (".exe" if sys.platform == "win32" and executable != "pip" else "")
            exe_path = os.path.join(base_path, exe_name)
            if not os.path.isfile(exe_path):
                self.log(f"{executable} not found in venv.", "#ff8888")
                return
            full_cmd = [exe_path] + args
            prefix = f"Running: {cmd}"
        else:
            self.log("Only 'pip', 'python', or 'python3' commands are allowed.", "#ff8888")
            return

        self.log(prefix, "#a0d0ff")
        threading.Thread(target=self.execute_custom_command, args=(full_cmd,), daemon=True).start()

    def execute_custom_command(self, full_cmd):
        try:
            process = subprocess.Popen(
                full_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            for line in process.stdout:
                self.root.after(0, self.log_line, line.rstrip())
            process.wait()
            color = "#88ff88" if process.returncode == 0 else "#ff8888"
            self.root.after(0, self.log, "Command completed.", color)
        except Exception as e:
            self.root.after(0, self.log, f"Error: {str(e)}", "#ff8888")

    def finalize_venv_action(self, success, message, venv_path):
        if success:
            self.current_venv = venv_path
            self.current_venv_label.config(text=venv_path)
            self.log(message, "#88ff88")
            self.update_button_states()
        else:
            self.log(message, "#ff8888")
        self.create_btn.config(state='normal')

    def update_button_states(self):
        state = 'normal' if self.current_venv else 'disabled'
        self.install_btn.config(state=state)
        self.uninstall_btn.config(state=state)
        self.list_packages_btn.config(state=state)
        self.update_all_btn.config(state=state)
        self.close_btn.config(state=state)

    def log_line(self, message, color="#dddddd"):
        self.output_text.configure(state='normal')
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.tag_add(color, "end-2l", "end-1l")
        self.output_text.tag_config(color, foreground=color)
        self.output_text.see(tk.END)
        self.output_text.configure(state='disabled')

    def log(self, message, color="#e0e0e0"):
        self.output_text.configure(state='normal')
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.tag_add(color, "end-2l", "end-1l")
        self.output_text.tag_config(color, foreground=color)

        separator = "─" * 80 + "\n"
        self.output_text.insert(tk.END, separator)
        self.output_text.tag_add("sep", "end-2l", "end-1l")
        self.output_text.tag_config("sep", foreground="#424242")

        self.output_text.see(tk.END)
        self.output_text.configure(state='disabled')

    def list_packages(self):
        if not self.current_venv:
            return
        pip_path = os.path.join(self.current_venv,
                                "Scripts" if sys.platform == "win32" else "bin",
                                "pip" + (".exe" if sys.platform == "win32" else ""))
        if not os.path.isfile(pip_path):
            self.log("pip not found in this venv.", "#ff8888")
            return

        self.log("Fetching installed packages...", "#a0d0ff")
        threading.Thread(target=self._run_list_packages, args=(pip_path,), daemon=True).start()

    def _run_list_packages(self, pip_path):
        try:
            result = subprocess.run([pip_path, "list", "--format=freeze"],
                                    capture_output=True, text=True, timeout=60)
            if result.returncode == 0:
                lines = [line.strip() for line in result.stdout.strip().splitlines() if line.strip()]
                if not lines:
                    self.root.after(0, self.log, "No packages installed yet.", "#aaaa88")
                else:
                    self.root.after(0, self.log, f"Installed packages ({len(lines)}):", "#88ff88")
                    for line in sorted(lines):
                        if "==" in line:
                            name, ver = line.split("==", 1)
                            self.root.after(0, self.log_line, f"  • {name.ljust(30)} == {ver}", "#ccffcc")
                    self.root.after(0, self.log, "", "#e0e0e0")
            else:
                self.root.after(0, self.log, "Failed to list packages.", "#ff8888")
        except Exception as e:
            self.root.after(0, self.log, f"Error: {str(e)}", "#ff8888")

    def update_all_packages(self):
        if not self.current_venv:
            return
        pip_path = os.path.join(self.current_venv,
                                "Scripts" if sys.platform == "win32" else "bin",
                                "pip" + (".exe" if sys.platform == "win32" else ""))
        if not os.path.isfile(pip_path):
            self.log("pip not found in this venv.", "#ff8888")
            return

        self.update_all_btn.config(state='disabled')
        self.log("Checking for outdated packages...", "#a0d0ff")
        threading.Thread(target=self._run_update_all, args=(pip_path,), daemon=True).start()

    def _run_update_all(self, pip_path):
        try:
            outdated = subprocess.run([pip_path, "list", "--outdated", "--format=freeze"],
                                      capture_output=True, text=True)
            if outdated.returncode != 0 or not outdated.stdout.strip():
                self.root.after(0, self.log, "All packages are up to date!", "#88ff88")
                self.root.after(0, lambda: self.update_all_btn.config(state='normal'))
                return

            packages = [line.split("==")[0].strip() for line in outdated.stdout.strip().splitlines() if "==" in line]

            if not packages:
                self.root.after(0, self.log, "All packages are up to date!", "#88ff88")
            else:
                self.root.after(0, self.log_line, f"Updating {len(packages)} package(s): {', '.join(packages)}")
                upgrade = subprocess.run([pip_path, "install", "--upgrade"] + packages,
                                         capture_output=True, text=True)
                for line in upgrade.stdout.strip().splitlines():
                    if line.strip():
                        self.root.after(0, self.log_line, line.strip())
                for line in upgrade.stderr.strip().splitlines():
                    if line.strip():
                        self.root.after(0, self.log_line, line.strip(), "#ff8888")
                if upgrade.returncode == 0:
                    self.root.after(0, self.log, "All outdated packages updated successfully!", "#88ff88")
                else:
                    self.root.after(0, self.log, "Some updates failed.", "#ff8888")
            self.root.after(0, lambda: self.update_all_btn.config(state='normal'))
        except Exception as e:
            self.root.after(0, self.log, f"Error during update: {str(e)}", "#ff8888")
            self.root.after(0, lambda: self.update_all_btn.config(state='normal'))

    def setup_dark_theme(self):
        if 'clam' in self.style.theme_names():
            self.style.theme_use('clam')
        bg = "#212121"
        fg = "#e0e0e0"
        select_bg = "#424242"
        button_bg = "#333333"
        highlight = "#00aaee"
        self.style.configure('.', background=bg, foreground=fg, font=("Helvetica", 10))
        self.style.configure('TLabel', background=bg, foreground=fg)
        self.style.configure('TButton', background=button_bg, foreground=fg, padding=8, font=("Helvetica", 10, "bold"))
        self.style.configure('TEntry',
                           fieldbackground=select_bg,
                           foreground=fg,
                           font=("Helvetica", 11),
                           padding=[12, 8, 12, 8])
        self.style.map('TButton',
                       background=[('active', highlight)],
                       foreground=[('active', 'white')])
        self.style.configure('Install.TButton', background="#0066cc", foreground="white")
        self.style.map('Install.TButton', background=[('active', '#0077ee')])
        self.style.configure('Uninstall.TButton', background="#cc4444", foreground="white")
        self.style.map('Uninstall.TButton', background=[('active', '#ee5555')])
        self.style.configure('Open.TButton', background="#2d862d", foreground="white")
        self.style.map('Open.TButton', background=[('active', '#3da53d')])
        self.style.configure('Close.TButton', background="#cc6600", foreground="white")
        self.style.map('Close.TButton', background=[('active', '#e67300')])
        self.style.configure('List.TButton', background="#666666", foreground="white")
        self.style.map('List.TButton', background=[('active', '#777777')])
        self.style.configure('Update.TButton', background="#8844cc", foreground="white")
        self.style.map('Update.TButton', background=[('active', '#9955ee')])
        self.root.configure(bg=bg)

    def __init__(self, root):
        self.root = root
        self.root.title("Python Virtual Environment Manager")
        self.root.geometry("1000x720")
        self.root.resizable(True, True)
        self.style = ttk.Style()
        self.setup_dark_theme()
        self.current_venv = None

        main_frame = ttk.Frame(root, padding="12")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title and help
        title_frame = ttk.Frame(main_frame)
        title_frame.grid(row=0, column=0, columnspan=3, pady=(0, 20), sticky=tk.W)
        ttk.Label(title_frame, text="Virtual Environment Manager", font=("Helvetica", 20, "bold"),
                  foreground="#bb88ff").pack(anchor=tk.W)
        self.help_btn = ttk.Button(main_frame, text="?", width=3, command=self.show_thony_help)
        self.help_btn.grid(row=0, column=3, padx=(0, 0), pady=(8, 0), sticky=tk.NE)

        # Row 1: Venv name + Create button (close to entry)
        ttk.Label(main_frame, text="New Venv Name:", font=("Helvetica", 11)).grid(row=1, column=0, sticky=tk.W, pady=12, padx=(0, 8))
        self.venv_name_entry = ttk.Entry(main_frame, width=40, font=("Helvetica", 11))
        self.venv_name_entry.insert(0, "myproject-env")
        self.venv_name_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=12, padx=(0, 8))
        self.create_btn = ttk.Button(main_frame, text="Create Venv", width=15, command=self.start_create_venv)
        self.create_btn.grid(row=1, column=2, padx=(8, 20), pady=12, sticky=tk.W)

        # Row 2: Location + Browse button (close to entry)
        ttk.Label(main_frame, text="Create In Folder:", font=("Helvetica", 11)).grid(row=2, column=0, sticky=tk.W, pady=(0, 12), padx=(0, 8))
        self.location_entry = ttk.Entry(main_frame, width=60, font=("Helvetica", 11))
        self.location_entry.insert(0, os.getcwd())
        self.location_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(0, 12), padx=(0, 8))
        self.browse_btn = ttk.Button(main_frame, text="Browse...", width=15, command=self.browse_location)
        self.browse_btn.grid(row=2, column=2, padx=(8, 20), pady=(0, 12), sticky=tk.W)

        sep = ttk.Separator(main_frame, orient='horizontal')
        sep.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(20, 15))

        # Package row: Install close to entry, Uninstall further right
        ttk.Label(main_frame, text="Package:", font=("Helvetica", 11)).grid(row=4, column=0, sticky=tk.W, pady=12, padx=(0, 8))
        self.package_entry = ttk.Entry(main_frame, width=40, font=("Helvetica", 11))
        self.package_entry.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=12, padx=(0, 8))
        self.install_btn = ttk.Button(main_frame, text="Install", width=12, style="Install.TButton", command=self.start_install_package)
        self.install_btn.grid(row=4, column=2, padx=(8, 20), pady=12, sticky=tk.W)  # Back near the entry
        self.uninstall_btn = ttk.Button(main_frame, text="Uninstall", width=12, style="Uninstall.TButton", command=self.start_uninstall_package)
        self.uninstall_btn.grid(row=4, column=2, padx=(120, 20), pady=12, sticky=tk.W)  # Moved further right

        # Current venv
        ttk.Label(main_frame, text="Current Venv:", font=("Helvetica", 12, "bold")).grid(row=5, column=0, sticky=tk.W, pady=(18, 6), padx=(0, 8))
        self.current_venv_label = ttk.Label(main_frame, text="None", foreground="#00ddff",
                                            font=("Helvetica", 12, "italic"), wraplength=800)
        self.current_venv_label.grid(row=5, column=1, columnspan=3, sticky=tk.W, pady=(18, 6))

        # Bottom buttons - Open/Close moved slightly right
        bottom_container = ttk.Frame(main_frame)
        bottom_container.grid(row=6, column=0, columnspan=4, pady=(30, 10), sticky=(tk.W, tk.E))

        left_buttons = ttk.Frame(bottom_container)
        left_buttons.pack(side=tk.LEFT)
        right_buttons = ttk.Frame(bottom_container)
        right_buttons.pack(side=tk.RIGHT, padx=(0, 40))  # Moves Open/Close a bit to the right

        self.list_packages_btn = ttk.Button(left_buttons, text="List Packages", style="List.TButton", command=self.list_packages)
        self.list_packages_btn.pack(side=tk.LEFT, padx=(0, 12))
        self.update_all_btn = ttk.Button(left_buttons, text="Update All Packages", style="Update.TButton", command=self.update_all_packages)
        self.update_all_btn.pack(side=tk.LEFT)

        self.close_btn = ttk.Button(right_buttons, text="Close Venv", style="Close.TButton", command=self.close_current_venv)
        self.close_btn.pack(side=tk.RIGHT, padx=(12, 0))
        self.open_btn = ttk.Button(right_buttons, text="Open Venv", style="Open.TButton", command=self.open_venv)
        self.open_btn.pack(side=tk.RIGHT)

        # Log
        ttk.Label(main_frame, text="Output Log:", font=("Helvetica", 12, "bold")).grid(row=7, column=0, sticky=(tk.W, tk.N), pady=(12, 6), padx=(0, 8))
        self.output_text = scrolledtext.ScrolledText(main_frame, height=18, state='disabled',
                                                    wrap=tk.WORD, background="#2b2b2b", foreground="#e0e0e0",
                                                    font=("Consolas", 11), insertbackground="#ffffff")
        self.output_text.grid(row=8, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 8))
        main_frame.rowconfigure(8, weight=1)

        # Custom command
        custom_frame = ttk.Frame(main_frame)
        custom_frame.grid(row=9, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(10, 0))
        ttk.Label(custom_frame, text="Custom Command (pip/python):", font=("Helvetica", 10, "italic")).pack(side=tk.LEFT, padx=(0, 8))
        self.custom_cmd_entry = ttk.Entry(custom_frame, font=("Consolas", 11))
        self.custom_cmd_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.custom_cmd_entry.bind("<Return>", self.run_custom_command)
        run_btn = ttk.Button(custom_frame, text="Run", command=self.run_custom_command)
        run_btn.pack(side=tk.RIGHT)

        self.update_button_states()


if __name__ == "__main__":
    root = tk.Tk()
    app = VenvManagerApp(root)
    root.mainloop()
