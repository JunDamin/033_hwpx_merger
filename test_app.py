"""Test script for HWP Merge Tool components."""
import sys

def test_imports():
    """Test all imports work."""
    from app.model.file_list_model import FileListModel, FileItem
    from app.view.file_list_view import FileListView
    from app.view.file_item_delegate import FileItemDelegate
    from app.commands import InsertFilesCommand, RemoveFilesCommand, MoveItemsCommand, SortCommand
    from app.merge import HwpSession, MergeWorker, MergeController
    from app.utils import filter_valid_files
    return True

def test_model():
    """Test FileListModel functionality."""
    from app.model.file_list_model import FileListModel

    model = FileListModel()
    assert model.rowCount() == 0, "Initial row count should be 0"

    # Test insert
    items = model.insert_items(0, ['C:/fake/test1.hwp', 'C:/fake/test2.hwpx'])
    assert model.rowCount() == 2, "Should have 2 items after insert"
    assert len(items) == 2, "Should return 2 inserted items"

    # Test duplicate detection
    model.insert_items(1, ['C:/fake/test1.hwp'])
    assert model.rowCount() == 3, "Should have 3 items"

    dup_count = sum(1 for item in model.items if item.is_duplicate)
    assert dup_count == 2, f"Should have 2 duplicates, got {dup_count}"

    # Test get_paths
    paths = model.get_paths()
    assert len(paths) == 3, "Should return 3 paths"

    # Test remove
    item_ids = [model.items[0].id]
    removed = model.remove_items_by_ids(item_ids)
    assert model.rowCount() == 2, "Should have 2 items after remove"

    return True

def test_file_filter():
    """Test file filtering."""
    from app.utils import filter_valid_files

    files = ['test.hwp', 'test.hwpx', 'test.pdf', 'test.docx', 'TEST.HWP']
    valid = filter_valid_files(files)

    assert len(valid) == 3, f"Should have 3 valid files, got {len(valid)}"
    assert 'test.hwp' in valid
    assert 'test.hwpx' in valid
    assert 'TEST.HWP' in valid
    assert 'test.pdf' not in valid

    return True

def test_commands():
    """Test undo commands."""
    from app.model.file_list_model import FileListModel
    from app.commands import InsertFilesCommand, RemoveFilesCommand, SortCommand

    model = FileListModel()

    # Test InsertFilesCommand
    cmd = InsertFilesCommand(model, 0, ['C:/a.hwp', 'C:/b.hwp'])
    cmd.redo()
    assert model.rowCount() == 2, "Should have 2 items after redo"

    cmd.undo()
    assert model.rowCount() == 0, "Should have 0 items after undo"

    cmd.redo()
    assert model.rowCount() == 2, "Should have 2 items after re-redo"

    return True

def main():
    tests = [
        ("Imports", test_imports),
        ("FileListModel", test_model),
        ("File Filter", test_file_filter),
        ("Commands", test_commands),
    ]

    results = []
    all_passed = True

    for name, test_func in tests:
        try:
            test_func()
            results.append(f"[PASS] {name}")
        except Exception as e:
            results.append(f"[FAIL] {name}: {e}")
            all_passed = False

    # Write results to file
    with open("test_results.txt", "w") as f:
        f.write("\n".join(results))
        f.write(f"\n\n{'All tests passed!' if all_passed else 'Some tests failed.'}\n")

    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
