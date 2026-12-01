"""Editor for collection metadata and workflow membership on the Workflows page."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from collection_store import create_collection, delete_collection, recordings_list, set_members, update_collection


class CollectionDetails(simpledialog.Dialog):
    def __init__(self, parent, collection=None):
        self.collection = collection or {"title": "", "target_app": "", "description": ""}
        self.values = None
        super().__init__(parent, title="Edit Collection" if collection else "New Collection")

    def body(self, parent):
        self.title_value = tk.StringVar(parent, self.collection["title"])
        self.app_value = tk.StringVar(parent, self.collection["target_app"])
        parent.columnconfigure(0, weight=1)
        ttk.Label(parent, text="Collection name").grid(row=0, column=0, sticky="w")
        title = ttk.Entry(parent, textvariable=self.title_value, width=48)
        title.grid(row=1, column=0, sticky="ew", pady=(3, 9))
        ttk.Label(parent, text="Target application (optional)").grid(row=2, column=0, sticky="w")
        ttk.Entry(parent, textvariable=self.app_value, width=48).grid(row=3, column=0, sticky="ew", pady=(3, 9))
        ttk.Label(parent, text="Description (optional)").grid(row=4, column=0, sticky="w")
        self.description = tk.Text(parent, width=48, height=5, wrap="word")
        self.description.grid(row=5, column=0, sticky="ew", pady=(3, 4))
        self.description.insert("1.0", self.collection["description"])
        return title

    def validate(self):
        title = self.title_value.get().strip()
        app = self.app_value.get().strip()
        description = self.description.get("1.0", "end-1c").strip()
        if not title or len(title) > 160 or len(app) > 200 or len(description) > 4000:
            messagebox.showwarning(
                "Check Collection Details",
                "Enter a collection name (1–160 characters). The application may have up to 200 "
                "characters and the description up to 4,000.",
                parent=self,
            )
            return False
        self.values = (title, app, description)
        return True


class WorkflowPicker(simpledialog.Dialog):
    def __init__(self, parent, workflows):
        self.workflows = workflows
        self.selected = ()
        super().__init__(parent, title="Add Workflows")

    def body(self, parent):
        ttk.Label(parent, text="Choose one or more recordings to add. Original files stay where they are.",
                  wraplength=430).pack(anchor="w", pady=(0, 7))
        table = ttk.Frame(parent)
        table.pack(fill="both", expand=True)
        self.list = tk.Listbox(table, width=58, height=min(len(self.workflows), 12), selectmode=tk.EXTENDED,
                               exportselection=False)
        self.list.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.list.yview)
        scroll.pack(side="right", fill="y")
        self.list.configure(yscrollcommand=scroll.set)
        for item in self.workflows:
            title = " ".join(item["title"].split())[:130]
            workflow_id = item["workflow"]
            self.list.insert("end", workflow_id if title == workflow_id else f"{title}  ·  {workflow_id}")
        return self.list

    def validate(self):
        choices = self.list.curselection()
        if not choices:
            messagebox.showinfo("Add Workflows", "Select at least one recording.", parent=self)
            return False
        self.selected = tuple(self.workflows[i]["workflow"] for i in choices)
        return True


class CollectionControls:
    """Mount actions beside the existing collection list; the owner handles display and icons."""

    def __init__(self, owner, parent):
        self.owner = owner
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(0, 6))
        self.edit_button = ttk.Button(bar, text="Edit Collection…", command=self.edit)
        self.delete_button = ttk.Button(bar, text="Delete Collection…", command=self.delete)
        self.add_button = ttk.Button(bar, text="Add Workflows…", command=self.add)
        self.remove_button = ttk.Button(bar, text="Remove from Collection", command=self.remove)
        for button in (self.edit_button, self.delete_button, self.add_button, self.remove_button):
            button.pack(side="left", padx=(0, 5))
        owner.members.configure(selectmode=tk.EXTENDED)
        owner.members.bind("<<ListboxSelect>>", self.refresh, add="+")
        owner.collection.bind("<<ComboboxSelected>>", self.refresh, add="+")
        self.refresh()

    def refresh(self, _event=None):
        collection = self.owner.collection.current() >= 0 and not self.owner.busy
        for button in (self.edit_button, self.delete_button, self.add_button):
            button.configure(state="normal" if collection else "disabled")
        self.remove_button.configure(state="normal" if collection and self.owner.members.curselection() else "disabled")

    def selection(self):
        if self.owner.busy or self.owner.collection.current() < 0:
            return None
        return self.owner.recordings.get(), self.owner.current()

    def new(self):
        if self.owner.busy:
            return
        details = CollectionDetails(self.owner.root)
        if details.values is not None:
            self.owner.save()
            item = create_collection(self.owner.recordings.get(), *details.values)
            self.owner.refresh(item["id"])
            self.owner.status.set("Collection created.")

    def edit(self):
        selected = self.selection()
        if not selected:
            return
        root, item = selected
        details = CollectionDetails(self.owner.root, item)
        if details.values is not None:
            update_collection(root, item["id"], *details.values)
            self.owner.refresh(item["id"])
            self.owner.status.set("Collection details saved.")

    def delete(self):
        selected = self.selection()
        if not selected:
            return
        root, item = selected
        title = " ".join(item["title"].split())
        if messagebox.askokcancel(
            "Delete Collection",
            f'Delete “{title}”? This removes the collection and its membership list. '
            "The original recordings and files will stay where they are.",
            icon="warning", default=messagebox.CANCEL, parent=self.owner.root,
        ):
            delete_collection(root, item["id"])
            self.owner.refresh()
            self.owner.status.set("Collection deleted. Original recordings were kept.")

    def add(self):
        selected = self.selection()
        if not selected:
            return
        root, item = selected
        existing = set(item["workflows"])
        choices = [value for value in recordings_list(root) if value["workflow"] not in existing]
        if not choices:
            messagebox.showinfo("Add Workflows", "No additional recordings were found in this recordings folder.",
                                parent=self.owner.root)
            return
        picked = WorkflowPicker(self.owner.root, choices).selected
        if picked:
            set_members(root, item["id"], picked, "add")
            self.owner.refresh(item["id"])
            self.owner.status.set("Added one workflow to the collection." if len(picked) == 1
                                  else f"Added {len(picked)} workflows to the collection.")

    def remove(self):
        selected = self.selection()
        if not selected:
            return
        root, item = selected
        workflows = tuple(item["recordings"][i]["workflow"] for i in self.owner.members.curselection()
                          if i < len(item["recordings"]))
        if workflows:
            set_members(root, item["id"], workflows, "remove")
            self.owner.refresh(item["id"])
            self.owner.status.set(f"Removed {len(workflows)} {'workflow' if len(workflows) == 1 else 'workflows'} from the collection. "
                                  "Original recordings were kept.")


def install(owner, parent):
    """Add the toolbar, returning an object whose refresh() tracks programmatic selection changes."""
    return CollectionControls(owner, parent)
