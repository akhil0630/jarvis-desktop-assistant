from core.memory import get_all_notes, remove_note, save_note


def add_note(content: str, user_id: int = 1) -> str:
    """Saves a new note or reminder to local SQLite memory.

    Args:
        content: The text of the note to save.
        user_id: The ID of the user owning the note.
    """
    cleaned = content.strip()
    if not cleaned:
        return "Please provide some text for the note."

    note_id = save_note(cleaned, user_id=user_id)
    return f"Saved note #{note_id}: {cleaned}"


def list_notes(user_id: int = 1) -> str:
    """Returns all saved notes for the user from local SQLite memory."""
    notes = get_all_notes(user_id=user_id)
    if not notes:
        return "You have no saved notes."
    formatted = [f"{n['id']}. {n['content']}" for n in notes]
    return "Here are your notes: " + " | ".join(formatted)


def delete_note(note_id: int, user_id: int = 1) -> str:
    """Deletes a saved note by its ID number.

    Args:
        note_id: The numeric ID of the note to delete.
        user_id: The ID of the user owning the note.
    """
    deleted = remove_note(int(note_id), user_id=user_id)
    if deleted:
        return f"Deleted note #{note_id}."
    return f"Note #{note_id} was not found."