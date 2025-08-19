import json
import os
from datetime import datetime
from collections import deque
import heapq

# ---------- Linked List Node for History ----------
class HistoryNode:
    def __init__(self, ticket_id, action):
        self.ticket_id = ticket_id
        self.action = action
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.next = None

# ---------- Linked List for Ticket History ----------
class TicketHistory:
    def __init__(self):
        self.head = None

    def add_action(self, ticket_id, action):
        new_node = HistoryNode(ticket_id, action)
        if not self.head:
            self.head = new_node
        else:
            current = self.head
            while current.next:
                current = current.next
            current.next = new_node

    def show_history(self):
        if not self.head:
            print("No ticket history yet.\n")
            return
        print("\n=== Ticket History ===")
        current = self.head
        while current:
            print(f"[Ticket {current.ticket_id}] {current.action} at {current.timestamp}")
            current = current.next
        print()

# ---------- File ----------
DATA_FILE = "data.json"

# ---------- Queues & Undo Stack ----------
standard_queue = deque()
priority_queue = []  
undo_stack = []      

# ---------- Helper Functions ----------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def generate_ticket_id(tickets):
    if not tickets:
        return 1
    return max(t["id"] for t in tickets) + 1

def rebuild_queues(tickets):
    """Fill priority and standard queues from open tickets after loading."""
    global priority_queue, standard_queue
    priority_queue = []
    standard_queue = deque()
    for t in tickets:
        if t["status"] == "Open":
            if t["priority"].lower() == "high":
                heapq.heappush(priority_queue, (-1, t["id"]))
            else:
                standard_queue.append(t["id"])

# ---------- Analytics Dashboard ----------
def show_dashboard(tickets):
    total = len(tickets)
    open_tickets = sum(1 for t in tickets if t["status"] == "Open")
    closed_tickets = total - open_tickets
    high_priority = sum(1 for t in tickets if t["priority"].lower() == "high")

    print("\n=== Ticket Analytics Dashboard ===")
    print(f"Total Tickets       : {total}")
    print(f"Open Tickets        : {open_tickets}")
    print(f"Closed Tickets      : {closed_tickets}")
    print(f"High Priority       : {high_priority}")
    print("=================================\n")

# ---------- Recursive Dependency Check ----------
def check_dependencies(ticket_id, tickets, visited=None):
    if visited is None:
        visited = set()
    if ticket_id in visited:
        return True
    visited.add(ticket_id)

    ticket = next((t for t in tickets if t["id"] == ticket_id), None)
    if not ticket:
        return False

    for dep_id in ticket["dependencies"]:
        dep_ticket = next((t for t in tickets if t["id"] == dep_id), None)
        if not dep_ticket or dep_ticket["status"] != "Closed":
            return False
        if not check_dependencies(dep_id, tickets, visited):
            return False
    return True

# ---------- Create Ticket ----------
def create_ticket(tickets, history):
    title = input("Enter ticket title: ")
    priority = input("Enter priority (Low/Medium/High): ").capitalize()
    dependencies_input = input("Enter dependency ticket IDs (comma-separated) or leave blank: ")

    dependencies = [int(d.strip()) for d in dependencies_input.split(",") if d.strip().isdigit()] if dependencies_input else []
    ticket_id = generate_ticket_id(tickets)

    ticket = {
        "id": ticket_id,
        "title": title,
        "priority": priority,
        "status": "Open",
        "dependencies": dependencies
    }
    tickets.append(ticket)
    save_data(tickets)

    history.add_action(ticket_id, "Created")

    if priority.lower() == "high":
        heapq.heappush(priority_queue, (-1, ticket_id))
    else:
        standard_queue.append(ticket_id)

    undo_stack.append(("create", ticket))

    print(f"✅ Ticket [{ticket_id}] created successfully!\n")

# ---------- View Tickets ----------
def view_tickets(tickets):
    if not tickets:
        print("No tickets found.\n")
        return
    print("\n=== All Tickets ===")
    for t in tickets:
        print(f"[{t['id']}] {t['title']} | Priority: {t['priority']} | Status: {t['status']}")
    print()

# ---------- Close Ticket ----------
def close_ticket(tickets, history):
    ticket_id_input = input("Enter ticket ID to close: ")
    if not ticket_id_input.isdigit():
        print("Invalid ticket ID.\n")
        return
    ticket_id = int(ticket_id_input)

    ticket = next((t for t in tickets if t["id"] == ticket_id), None)
    if not ticket:
        print(f"Ticket [{ticket_id}] not found.\n")
        return
    if ticket["status"] == "Closed":
        print(f"Ticket [{ticket_id}] is already closed.\n")
        return

    ticket["status"] = "Closed"
    save_data(tickets)
    history.add_action(ticket_id, "Closed")

    undo_stack.append(("close", ticket_id))

    print(f"✅ Ticket [{ticket_id}] closed successfully!\n")

# ---------- Process Tickets ----------
def process_ticket(tickets, history):
    if priority_queue:
        _, ticket_id = heapq.heappop(priority_queue)
        print(f"Processing HIGH priority ticket [{ticket_id}]...")
    elif standard_queue:
        ticket_id = standard_queue.popleft()
        print(f"Processing standard ticket [{ticket_id}]...")
    else:
        print("No tickets in queue.\n")
        return

    ticket = next((t for t in tickets if t["id"] == ticket_id), None)
    if ticket and ticket["status"] == "Open":
        ticket["status"] = "Closed"
        save_data(tickets)
        history.add_action(ticket_id, "Processed & Closed")
        undo_stack.append(("close", ticket_id))
        print(f"✅ Ticket [{ticket_id}] processed and closed.\n")
    else:
        print(f"⚠ Ticket [{ticket_id}] already closed or not found.\n")

# ---------- Undo Last Action ----------
def undo_last_action(tickets, history):
    if not undo_stack:
        print("No actions to undo.\n")
        return

    action, data = undo_stack.pop()

    if action == "create":
        ticket = data
        tickets[:] = [t for t in tickets if t["id"] != ticket["id"]]
        save_data(tickets)
        history.add_action(ticket["id"], "Undo Create")
        print(f"⏪ Ticket [{ticket['id']}] creation undone.\n")

        if ticket["priority"].lower() == "high":
            global priority_queue
            priority_queue = [(p, tid) for p, tid in priority_queue if tid != ticket["id"]]
            heapq.heapify(priority_queue)
        else:
            try:
                standard_queue.remove(ticket["id"])
            except ValueError:
                pass

    elif action == "close":
        ticket_id = data
        ticket = next((t for t in tickets if t["id"] == ticket_id), None)
        if ticket:
            ticket["status"] = "Open"
            save_data(tickets)
            history.add_action(ticket_id, "Undo Close")
            print(f"⏪ Ticket [{ticket_id}] reopening undone.\n")

# ---------- Main Menu ----------
def main():
    tickets = load_data()
    rebuild_queues(tickets)
    history = TicketHistory()

    while True:
        print("=== Help Desk Ticket System ===")
        print("1. Create Ticket")
        print("2. View Tickets")
        print("3. Show Dashboard")
        print("4. Check Ticket Dependencies")
        print("5. Show Ticket History")
        print("6. Process Ticket")
        print("7. Undo Last Action")
        print("8. Close Ticket")
        print("9. Exit")

        choice = input("Enter choice: ")

        if choice == "1":
            create_ticket(tickets, history)
        elif choice == "2":
            view_tickets(tickets)
        elif choice == "3":
            tickets = load_data()
            rebuild_queues(tickets)
            show_dashboard(tickets)
        elif choice == "4":
            ticket_id_input = input("Enter ticket ID to check: ")
            if not ticket_id_input.isdigit():
                print("Invalid ticket ID.\n")
                continue
            ticket_id = int(ticket_id_input)
            if check_dependencies(ticket_id, tickets):
                print("✅ All dependencies resolved. You can proceed.\n")
            else:
                print("⚠ Dependencies not resolved yet.\n")
        elif choice == "5":
            history.show_history()
        elif choice == "6":
            process_ticket(tickets, history)
        elif choice == "7":
            undo_last_action(tickets, history)
        elif choice == "8":
            close_ticket(tickets, history)
        elif choice == "9":
            print("Exiting... Goodbye!")
            break
        else:
            print("Invalid choice. Try again.\n")

if __name__ == "__main__":
    main()



