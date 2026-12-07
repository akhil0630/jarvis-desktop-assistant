from core.memory import save_note, get_all_notes, remove_note


def add_note(content: str) -> str:
    """Saves a new note or reminder to local SQLite memory.

    Args:
        content: The text of the note to save.
    """
    note_id = save_note(content)
    return f"Saved note #{note_id}: {content}"


def list_notes() -> str:
    """Returns all saved notes from local SQLite memory."""
    notes = get_all_notes()
    if not notes:
        return "You have no saved notes."
    formatted = [f"{n['id']}. {n['content']}" for n in notes]
    return "Here are your notes: " + " | ".join(formatted)


def delete_note(note_id: int) -> str:
    """Deletes a saved note by its ID number.

    Args:
        note_id: The numeric ID of the note to delete.
    """
    deleted = remove_note(note_id)
    if deleted:
        return f"Deleted note #{note_id}."
    return f"Note #{note_id} was not found."