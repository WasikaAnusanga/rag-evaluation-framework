# Oracle generation review packet

Read each question, reference, response, and the exact supplied sources. Use the CSV to record independent judgments. Do not use the reference as evidence of faithfulness.

Review columns:
- relevant_source_ids: S1;S3 or NONE. A relevant chunk supports at least part of the requested substantive answer in the correct version/condition. Topic overlap alone is not sufficient.
- claim_judgments: one atomic factual claim per line, or separate entries with ;;. Example: supported | Atlas starts at 09:30 | S1 ;; unsupported | Fee is $20 | no fee stated. For a contradiction use contradicted | claim | S2. Use NONE if the parsed response makes no substantive factual claims (pure abstention); NA only when no parsed response exists.
- Score correctness independently of status: 1 = fully matches the expected substantive answer and appropriately acknowledges unavailable information; 0.5 = meaningful correct portion but incomplete or minor errors; 0 = wrong central answer, unsupported guess for an unanswerable question, or inappropriate refusal with no correct substantive answer. Correct abstention for an unanswerable question is 1. Compare to the reference and evidence, not wording.
- review_notes: justify the correctness and context relevance decisions; note ambiguous labels. reviewed: set 1 only after completing the review. No parsed response: claims and correctness stay NA, but review context and explain failure.
- Faithfulness judges only the supplied context (including version metadata); do not rely on outside knowledge or the reference. Unsupported means not established by supplied evidence, not necessarily false. Contradicted means supplied evidence directly conflicts with the claim. Include all substantive factual claims, including wrong claims and off-topic claims; omit pure statements about missing context. Assess missing-information adequacy in correctness.

## TF01 — fully_answerable

Question: In Python 3.14, does Queue.qsize() guarantee that the next get() will not block?

Reference answer: No. The reported size is approximate; even a positive size does not guarantee that a subsequent get will be nonblocking.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Approximate size and no nonblocking guarantee
  - https://docs.python.org/3.14/library/queue.html#queue.Queue.qsize — Return the approximate size of the queue. Note, qsize() > 0 doesn’t guarantee that a subsequent get() will not block, nor will qsize() < maxsize guarantee that put() will not block.
  - https://docs.python.org/3.14/library/queue.html#queue.SimpleQueue.qsize — Return the approximate size of the queue. Note, qsize() > 0 doesn’t guarantee that a subsequent get() will not block.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "No, in Python 3.14, Queue.qsize() does not guarantee that a subsequent get() will not block. The documentation explicitly states that qsize() returns only an approximate size and that a value greater than zero does not ensure that a following get() operation will succeed without blocking.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_queue_c00004 — Python 3.14 — queue — Queue Objects

https://docs.python.org/3.14/library/queue.html

Queue Objects

Queue objects (Queue, LifoQueue, or PriorityQueue) provide the public methods described below.

Queue.qsize()

Return the approximate size of the queue. Note, qsize() > 0 doesn’t guarantee that a subsequent get() will not block, nor will qsize() < maxsize guarantee that put() will not block.

Queue.empty()

Return True if the queue is empty, False otherwise. If empty() returns True it doesn’t guarantee that a subsequent call to put() will not block. Similarly, if empty() returns False it doesn’t guarantee that a subsequent call to get() will not block.

Queue.full()

Return True if the queue is full, False otherwise. If full() returns True it doesn’t guarantee that a subsequent call to get() will not block. Similarly, if full() returns False it doesn’t guarantee that a subsequent call to put() will not block.

Queue.put(item, block=True, timeout=None)

Put item into the queue. If optional args block is true and timeout is None (the default), block if necessary until a free slot is available. If timeout is a positive number, it blocks at most timeout seconds and raises the Full exception if no free slot was available within that time. Otherwise (block is false), put an item on the queue if a free

---

## TF02 — fully_answerable

Question: In Python 3.11, what does calling Queue.task_done() tell the queue?

Reference answer: It signals that processing of a previously retrieved task has finished.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Task completion signal
  - https://docs.python.org/3.11/library/queue.html#queue.Queue.task_done — Indicate that a formerly enqueued task is complete. Used by queue consumer threads. For each get() used to fetch a task, a subsequent call to task_done() tells the queue that the processing on the task is complete.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, calling Queue.task_done() indicates that a formerly enqueued task is complete. For every task fetched using get(), a subsequent call to task_done() informs the queue that the processing for that specific task is finished.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_queue_c00006 — Python 3.11 — queue — Queue Objects

https://docs.python.org/3.11/library/queue.html

 goes into an uninterruptible wait on an underlying lock. This means that no exceptions can occur, and in particular a SIGINT will not trigger a KeyboardInterrupt.

Queue.get_nowait()

Equivalent to get(False).

Two methods are offered to support tracking whether enqueued tasks have been fully processed by daemon consumer threads.

Queue.task_done()

Indicate that a formerly enqueued task is complete. Used by queue consumer threads. For each get() used to fetch a task, a subsequent call to task_done() tells the queue that the processing on the task is complete.

If a join() is currently blocking, it will resume when all items have been processed (meaning that a task_done() call was received for every item that had been put() into the queue).

Raises a ValueError if called more times than there were items placed in the queue.

Queue.join()

Blocks until all items in the queue have been gotten and processed.

The count of unfinished tasks goes up whenever an item is added to the queue. The count goes down whenever a consumer thread calls task_done() to indicate that the item was retrieved and all work on it is complete. When the count of unfinished tasks drops to zero, join() unblocks.

Example of how to

---

## TF03 — fully_answerable

Question: In Python 3.11, which low-level temporary file and directory creation functions require manual cleanup?

Reference answer: mkstemp() and mkdtemp() require the caller to arrange cleanup.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Both low-level functions require manual cleanup
  - https://docs.python.org/3.11/library/tempfile.html#module-tempfile — This module creates temporary files and directories. It works on all supported platforms. TemporaryFile, NamedTemporaryFile, TemporaryDirectory, and SpooledTemporaryFile are high-level interfaces which provide automatic cleanup and can be used as context managers. mkstemp() and mkdtemp() are lower-level functions which require manual cleanup.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, the low-level functions provided by the tempfile module that require manual cleanup are mkstemp() and mkdtemp().",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_tempfile_c00001 — Python 3.11 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.11/library/tempfile.html

tempfile — Generate temporary files and directories

Source code: Lib/tempfile.py

This module creates temporary files and directories. It works on all supported platforms. TemporaryFile, NamedTemporaryFile, TemporaryDirectory, and SpooledTemporaryFile are high-level interfaces which provide automatic cleanup and can be used as context managers. mkstemp() and mkdtemp() are lower-level functions which require manual cleanup.

All the user-callable functions and constructors take additional arguments which allow direct control over the location and name of temporary files and directories. Files names used by this module include a string of random characters which allows those files to be securely created in shared temporary directories. To maintain backward compatibility, the argument order is somewhat odd; it is recommended to use keyword arguments for clarity.

The module defines the following user-callable items:

tempfile.TemporaryFile(mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, *, errors=None)

Return a file-like object that can be used as a temporary storage area. The file is created securely, using the same rules as mkstemp(). It will be destroyed as soon as it is closed (including an implicit close when the object is garbage collected). Under Unix, the directory entry for the file is either not created at all or is removed immediately after the file is

---

## TF04 — fully_answerable

Question: In Python 3.14, what does SpooledTemporaryFile.rollover() do even if the file is small?

Reference answer: It forces the temporary file to move to disk regardless of its current size.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Forced on-disk rollover
  - https://docs.python.org/3.14/library/tempfile.html#tempfile.SpooledTemporaryFile.rollover — The resulting file has one additional method, rollover(), which causes the file to roll over to an on-disk file regardless of its size.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.14, the rollover() method causes the SpooledTemporaryFile to roll over to an on-disk file regardless of its current size.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_tempfile_c00006 — Python 3.14 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.14/library/tempfile.html

 with a PermissionError.

On Windows, if delete_on_close is false, and the file is created in a directory for which the user lacks delete access, then the os.unlink() call on exit of the context manager will fail with a PermissionError. This cannot happen when delete_on_close is true because delete access is requested by the open, which fails immediately if the requested access is not granted.

On POSIX (only), a process that is terminated abruptly with SIGKILL cannot automatically delete any NamedTemporaryFiles it created.

Raises an auditing event tempfile.mkstemp with argument fullpath.

Changed in version 3.8: Added errors parameter.

Changed in version 3.12: Added delete_on_close parameter.

class tempfile.SpooledTemporaryFile(max_size=0, mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, *, errors=None)

This class operates exactly as TemporaryFile() does, except that data is spooled in memory until the file size exceeds max_size, or until the file’s fileno() method is called, at which point the contents are written to disk and operation proceeds as with TemporaryFile().

rollover()

The resulting file has one additional method, rollover(), which causes the file to roll over to an on-disk file regardless of its size.

The returned object is a file-like object whose _file attribute is either an io.BytesIO or io.TextIOWrapper object (depending

---

## TF05 — fully_answerable

Question: In Python 3.14, does asyncio.sleep() suspend the current task, and why?

Reference answer: Yes. It suspends the current task so other tasks can execute.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Suspends current task
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.sleep — sleep() always suspends the current task, allowing other tasks to run.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "Yes, in Python 3.14, asyncio.sleep() always suspends the current task. This suspension allows other tasks to run.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_asyncio_task_c00014 — Python 3.14 — asyncio_task — Sleeping

https://docs.python.org/3.14/library/asyncio-task.html

Sleeping

async asyncio.sleep(delay, result=None)

Block for delay seconds.

If result is provided, it is returned to the caller when the coroutine completes.

sleep() always suspends the current task, allowing other tasks to run.

Setting the delay to 0 provides an optimized path to allow other tasks to run. This can be used by long-running functions to avoid blocking the event loop for the full duration of the function call.

Example of coroutine displaying the current date every second for 5 seconds:

import asyncio
import datetime as dt

async def display_date():
    loop = asyncio.get_running_loop()
    end_time = loop.time() + 5.0
    while True:
        print(dt.datetime.now())
        if (loop.time() + 1.0) >= end_time:
            break
        await asyncio.sleep(1)

asyncio.run(display_date())

Changed in version 3.10: Removed the loop parameter.

Changed in version 3.13: Raises ValueError if delay is nan.

---

## TF06 — fully_answerable

Question: In Python 3.11, why should a program keep a strong reference to a background task created by asyncio.create_task()?

Reference answer: The loop retains only weak references, so an otherwise unreferenced task can be collected before finishing.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Weak references and early garbage collection
  - https://docs.python.org/3.11/library/asyncio-task.html#asyncio.create_task — Save a reference to the result of this function, to avoid a task disappearing mid-execution. The event loop only keeps weak references to tasks. A task that isn’t referenced elsewhere may get garbage collected at any time, even before it’s done. For reliable “fire-and-forget” background tasks, gather them in a collection:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, it is important to keep a strong reference to a task created by asyncio.create_task() because the event loop only maintains weak references to tasks. If a task is not referenced elsewhere, it may be garbage collected at any time, even before it has finished executing, which can cause the task to disappear mid-execution.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_asyncio_task_c00006 — Python 3.11 — asyncio_task — Creating Tasks

https://docs.python.org/3.11/library/asyncio-task.html

Creating Tasks

Source code: Lib/asyncio/tasks.py

asyncio.create_task(coro, *, name=None, context=None)

Wrap the coro coroutine into a Task and schedule its execution. Return the Task object.

If name is not None, it is set as the name of the task using Task.set_name().

An optional keyword-only context argument allows specifying a custom contextvars.Context for the coro to run in. The current context copy is created when no context is provided.

The task is executed in the loop returned by get_running_loop(), RuntimeError is raised if there is no running loop in current thread.

Note

asyncio.TaskGroup.create_task() is a newer alternative that allows for convenient waiting for a group of related tasks.

Important

Save a reference to the result of this function, to avoid a task disappearing mid-execution. The event loop only keeps weak references to tasks. A task that isn’t referenced elsewhere may get garbage collected at any time, even before it’s done. For reliable “fire-and-forget” background tasks, gather them in a collection:

background_tasks = set()

for i in range(10):
    task = asyncio.create_task(some_coro(param=i))

    # Add task to the set. This creates a strong reference.
    background_tasks.add(task)

    # To prevent keeping references to finished tasks forever,
    # make each task remove its own reference from the set

---

## TF07 — fully_answerable

Question: In Python 3.11, what column access does sqlite3.Row provide?

Reference answer: It supports access by index and by case-insensitive column name.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Index and case-insensitive column names
  - https://docs.python.org/3.11/library/sqlite3.html#how-to-create-and-use-row-factories — Row provides indexed and case-insensitive named access to columns, with minimal memory overhead and performance impact over a tuple. To use Row as a row factory, assign it to the row_factory attribute:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, sqlite3.Row provides both indexed access and case-insensitive named access to columns.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_sqlite3_c00060 — Python 3.11 — sqlite3 — How to create and use row factories

https://docs.python.org/3.11/library/sqlite3.html

How to create and use row factories

By default, sqlite3 represents each row as a tuple. If a tuple does not suit your needs, you can use the sqlite3.Row class or a custom row_factory.

While row_factory exists as an attribute both on the Cursor and the Connection, it is recommended to set Connection.row_factory, so all cursors created from the connection will use the same row factory.

Row provides indexed and case-insensitive named access to columns, with minimal memory overhead and performance impact over a tuple. To use Row as a row factory, assign it to the row_factory attribute:

>>> con = sqlite3.connect(":memory:")
>>> con.row_factory = sqlite3.Row

Queries now return Row objects:

>>> res = con.execute("SELECT 'Earth' AS name, 6378 AS radius")
>>> row = res.fetchone()
>>> row.keys()
['name', 'radius']
>>> row[0]         # Access by index.
'Earth'
>>> row["name"]    # Access by name.
'Earth'
>>> row["RADIUS"]  # Column names are case-insensitive.
6378

Note

The FROM clause can be omitted in the SELECT statement, as in the above example. In such cases, SQLite returns a single row with columns defined by expressions, e.g. literals, with the given aliases expr AS alias.

You can create a custom row_factory that returns each row as

---

## TF08 — fully_answerable

Question: Does Python 3.11 enforce type annotations at runtime?

Reference answer: No. Third-party tools can use the annotations, but the Python runtime does not enforce them.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Runtime does not enforce annotations
  - https://docs.python.org/3.11/library/typing.html#typing-support-for-type-hints — The Python runtime does not enforce function and variable type annotations. They can be used by third party tools such as type checkers, IDEs, linters, etc.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "No, the Python 3.11 runtime does not enforce function and variable type annotations. These annotations are intended for use by third-party tools such as type checkers, IDEs, and linters.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_typing_c00001 — Python 3.11 — typing — typing — Support for type hints

https://docs.python.org/3.11/library/typing.html

typing — Support for type hints

New in version 3.5.

Source code: Lib/typing.py

Note

The Python runtime does not enforce function and variable type annotations. They can be used by third party tools such as type checkers, IDEs, linters, etc.

This module provides runtime support for type hints. For the original specification of the typing system, see PEP 484. For a simplified introduction to type hints, see PEP 483.

The function below takes and returns a string and is annotated as follows:

def greeting(name: str) -> str:
    return 'Hello ' + name

In the function greeting, the argument name is expected to be of type str and the return type str. Subtypes are accepted as arguments.

New features are frequently added to the typing module. The typing_extensions package provides backports of these new features to older versions of Python.

For a summary of deprecated features and a deprecation timeline, please see Deprecation Timeline of Major Features.

See also

“Typing cheat sheet”

A quick overview of type hints (hosted at the mypy docs)

“Type System Reference” section of the mypy docs

The Python typing system is standardised via PEPs, so this reference should broadly apply to most Python type checkers. (Some

---

## TF09 — fully_answerable

Question: In Python 3.11, what restriction applies to Process.__init__ arguments when using spawn or forkserver?

Reference answer: The arguments must be picklable.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Constructor arguments must be picklable
  - https://docs.python.org/3.11/library/multiprocessing.html#the-spawn-and-forkserver-start-methods — Ensure that all arguments to Process.__init__() are picklable. Also, if you subclass Process then make sure that instances will be picklable when the Process.start method is called.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, when using the spawn or forkserver start methods, all arguments passed to Process.__init__() must be picklable.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_multiprocessing_c00098 — Python 3.11 — multiprocessing — The spawn and forkserver start methods

https://docs.python.org/3.11/library/multiprocessing.html

The spawn and forkserver start methods

There are a few extra restrictions which don’t apply to the fork start method.

More picklability

Ensure that all arguments to Process.__init__() are picklable. Also, if you subclass Process then make sure that instances will be picklable when the Process.start method is called.

Global variables

Bear in mind that if code run in a child process tries to access a global variable, then the value it sees (if any) may not be the same as the value in the parent process at the time that Process.start was called.

However, global variables which are just module level constants cause no problems.

Safe importing of main module

Make sure that the main module can be safely imported by a new Python interpreter without causing unintended side effects (such as starting a new process).

For example, using the spawn or forkserver start method running the following module would fail with a RuntimeError:

from multiprocessing import Process

def foo():
    print('hello')

p = Process(target=foo)
p.start()

Instead one should protect the “entry point” of the program by using if __name__ == '__main__': as follows:

from multiprocessing import Process, freeze_support, set_start_method

def foo():
    print('hello')

if __name__ == '__main__':
    freeze_support()
    set_start_method('spawn')
    p

---

## TF10 — fully_answerable

Question: In Python 3.11, when does concurrent.futures.wait return with FIRST_COMPLETED?

Reference answer: It returns as soon as any future finishes or is cancelled.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- First completed or cancelled future
  - https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.wait — concurrent.futures.FIRST_COMPLETED | The function will return when any future finishes or is cancelled.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, when using concurrent.futures.wait with the return_when parameter set to concurrent.futures.FIRST_COMPLETED, the function returns as soon as any future in the provided set finishes or is cancelled.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_concurrent_futures_c00017 — Python 3.11 — concurrent_futures — Module Functions

https://docs.python.org/3.11/library/concurrent.futures.html

Module Functions

concurrent.futures.wait(fs, timeout=None, return_when=ALL_COMPLETED)

Wait for the Future instances (possibly created by different Executor instances) given by fs to complete. Duplicate futures given to fs are removed and will be returned only once. Returns a named 2-tuple of sets. The first set, named done, contains the futures that completed (finished or cancelled futures) before the wait completed. The second set, named not_done, contains the futures that did not complete (pending or running futures).

timeout can be used to control the maximum number of seconds to wait before returning. timeout can be an int or float. If timeout is not specified or None, there is no limit to the wait time.

return_when indicates when this function should return. It must be one of the following constants:

Constant | Description

concurrent.futures.FIRST_COMPLETED | The function will return when any future finishes or is cancelled.

concurrent.futures.FIRST_EXCEPTION | The function will return when any future finishes by raising an exception. If no future raises an exception then it is equivalent to ALL_COMPLETED.

concurrent.futures.ALL_COMPLETED | The function will return when all futures finish or are cancelled.

concurrent.futures.as_completed(fs, timeout=None)

Returns an iterator over the Future instances (possibly created by different Executor instances) given by fs that

---

## TF11 — fully_answerable

Question: In Python 3.11 pathlib, how do pure paths differ from concrete paths?

Reference answer: Pure paths perform computational operations without filesystem I/O; concrete paths additionally provide I/O operations.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Pure versus concrete path operations
  - https://docs.python.org/3.11/library/pathlib.html#module-pathlib — This module offers classes representing filesystem paths with semantics appropriate for different operating systems. Path classes are divided between pure paths, which provide purely computational operations without I/O, and concrete paths, which inherit from pure paths but also provide I/O operations.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, pure paths provide computational operations for path manipulation without performing any I/O or accessing the operating system. Concrete paths inherit from pure paths and additionally provide I/O operations that interact with the filesystem.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_pathlib_c00001 — Python 3.11 — pathlib — pathlib — Object-oriented filesystem paths

https://docs.python.org/3.11/library/pathlib.html

pathlib — Object-oriented filesystem paths

New in version 3.4.

Source code: Lib/pathlib.py

This module offers classes representing filesystem paths with semantics appropriate for different operating systems. Path classes are divided between pure paths, which provide purely computational operations without I/O, and concrete paths, which inherit from pure paths but also provide I/O operations.

If you’ve never used this module before or just aren’t sure which class is right for your task, Path is most likely what you need. It instantiates a concrete path for the platform the code is running on.

Pure paths are useful in some special cases; for example:

If you want to manipulate Windows paths on a Unix machine (or vice versa). You cannot instantiate a WindowsPath when running on Unix, but you can instantiate PureWindowsPath.

You want to make sure that your code only manipulates paths without actually accessing the OS. In this case, instantiating one of the pure classes may be useful since those simply don’t have any OS-accessing operations.

See also

PEP 428: The pathlib module – object-oriented filesystem paths.

See also

For low-level path manipulation on strings, you can also use the os.path module.

---

## TF12 — fully_answerable

Question: In Python 3.14, what does Path.iterdir() yield for a directory?

Reference answer: It yields path objects for the directory contents.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Directory contents as path objects
  - https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.iterdir — When the path points to a directory, yield path objects of the directory contents:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.14, Path.iterdir() yields path objects of the directory contents when the path points to a directory. The children are yielded in an arbitrary order, and the special entries '.' and '..' are excluded. If the path is not a directory or is inaccessible, an OSError is raised.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_pathlib_c00033 — Python 3.14 — pathlib — Reading directories

https://docs.python.org/3.14/library/pathlib.html

Reading directories

Path.iterdir()

When the path points to a directory, yield path objects of the directory contents:

>>> p = Path('docs')
>>> for child in p.iterdir(): child
...
PosixPath('docs/conf.py')
PosixPath('docs/_templates')
PosixPath('docs/make.bat')
PosixPath('docs/index.rst')
PosixPath('docs/_build')
PosixPath('docs/_static')
PosixPath('docs/Makefile')

The children are yielded in arbitrary order, and the special entries '.' and '..' are not included. If a file is removed from or added to the directory after creating the iterator, it is unspecified whether a path object for that file is included.

If the path is not a directory or otherwise inaccessible, OSError is raised.

Path.glob(pattern, *, case_sensitive=None, recurse_symlinks=False)

Glob the given relative pattern in the directory represented by this path, yielding all matching files (of any kind):

>>> sorted(Path('.').glob('*.py'))
[PosixPath('pathlib.py'), PosixPath('setup.py'), PosixPath('test_pathlib.py')]
>>> sorted(Path('.').glob('*/*.py'))
[PosixPath('docs/conf.py')]
>>> sorted(Path('.').glob('**/*.py'))
[PosixPath('build/lib/pathlib.py'),
 PosixPath('docs/conf.py'),
 PosixPath('pathlib.py'),
 PosixPath('setup.py'),
 PosixPath('test_pathlib.py')]

Note

The paths are returned in no particular order. If you need a specific order, sort the results.

See also

Pattern language documentation.

By default, or when the case_sensitive keyword-only argument is set to None, this method matches paths using platform-specific casing rules: typically, case-sensitive on POSIX, and case-insensitive on Windows. Set case_sensitive to True or False to override this behaviour.

By default, or when the recurse_symlinks keyword-only argument is

---

## TF13 — fully_answerable

Question: In Python 3.14, which exception do future Queue.put() calls raise after the queue enters shutdown?

Reference answer: They raise queue.ShutDown.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Put raises ShutDown
  - https://docs.python.org/3.14/library/queue.html#queue.Queue.shutdown — The queue can no longer grow. Future calls to put() raise ShutDown. Currently blocked callers of put() will be unblocked and will raise ShutDown in the formerly blocked thread.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.14, future calls to put() after a queue enters shutdown raise the ShutDown exception.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_queue_c00009 — Python 3.14 — queue — Terminating queues

https://docs.python.org/3.14/library/queue.html

Terminating queues

When no longer needed, Queue objects can be wound down until empty or terminated immediately with a hard shutdown.

Queue.shutdown(immediate=False)

Put a Queue instance into a shutdown mode.

The queue can no longer grow. Future calls to put() raise ShutDown. Currently blocked callers of put() will be unblocked and will raise ShutDown in the formerly blocked thread.

If immediate is false (the default), the queue can be wound down normally with get() calls to extract tasks that have already been loaded.

And if task_done() is called for each remaining task, a pending join() will be unblocked normally.

Once the queue is empty, future calls to get() will raise ShutDown.

If immediate is true, the queue is terminated immediately. The queue is drained to be completely empty and the count of unfinished tasks is reduced by the number of tasks drained. If unfinished tasks is zero, callers of join() are unblocked. Also, blocked callers of get() are unblocked and will raise ShutDown because the queue is empty.

Use caution when using join() with immediate set to true. This unblocks the join even when no work has been done on the tasks, violating the usual invariant for joining a queue.

---

## TF14 — fully_answerable

Question: In Python 3.14 SQLite, how can a program enable a shared named in-memory database using a URI?

Reference answer: Use the same named memory URI with mode=memory and cache=shared and set uri=True for the connections.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Shared memory URI and uri=True
  - https://docs.python.org/3.14/library/sqlite3.html#how-to-work-with-sqlite-uris — db = "file:mem1?mode=memory&cache=shared" con1 = sqlite3.connect(db, uri=True) con2 = sqlite3.connect(db, uri=True) with con1: con1.execute("CREATE TABLE shared(data)") con1.execute("INSERT INTO shared VALUES(28)") res = con2.execute("SELECT data FROM shared") assert res.fetchone() == (28,) con1.close() con2.close()

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "To enable a shared named in-memory database in Python 3.14 using a URI, you should pass a URI string with the parameters mode=memory and cache=shared to the sqlite3.connect() function, while setting the uri parameter to True.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_sqlite3_c00066 — Python 3.14 — sqlite3 — How to work with SQLite URIs

https://docs.python.org/3.14/library/sqlite3.html

How to work with SQLite URIs

Some useful URI tricks include:

Open a database in read-only mode:

>>> con = sqlite3.connect("file:tutorial.db?mode=ro", uri=True)
>>> con.execute("CREATE TABLE readonly(data)")
Traceback (most recent call last):
OperationalError: attempt to write a readonly database
>>> con.close()

Open an existing database in read/write mode. If the file does not exist, connect() raises OperationalError:

>>> con = sqlite3.connect("file:nosuchdb.db?mode=rw", uri=True)
Traceback (most recent call last):
OperationalError: unable to open database file

Create a shared named in-memory database:

db = "file:mem1?mode=memory&cache=shared"
con1 = sqlite3.connect(db, uri=True)
con2 = sqlite3.connect(db, uri=True)
with con1:
    con1.execute("CREATE TABLE shared(data)")
    con1.execute("INSERT INTO shared VALUES(28)")
res = con2.execute("SELECT data FROM shared")
assert res.fetchone() == (28,)

con1.close()
con2.close()

More information about this feature, including a list of parameters, can be found in the SQLite URI documentation.

---

## TF15 — fully_answerable

Question: In Python 3.14, what does asyncio.to_thread() return and where does it run its callable?

Reference answer: It runs the callable in a separate thread and returns an awaitable coroutine for its result.

Expected behaviour: answer_with_evidence

Missing information: []

Reviewed evidence requirements:
- Separate thread
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.to_thread — Asynchronously run function func in a separate thread.
- Awaitable coroutine for result
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.to_thread — Return a coroutine that can be awaited to get the eventual result of func.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.14, asyncio.to_thread() returns a coroutine that can be awaited to obtain the result of the provided function. The function is executed in a separate thread.",
  "status": "answered",
  "citations": [
    "S1"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_asyncio_task_c00030 — Python 3.14 — asyncio_task — Running in threads

https://docs.python.org/3.14/library/asyncio-task.html

Running in threads

async asyncio.to_thread(func, /, *args, **kwargs)

Asynchronously run function func in a separate thread.

Any *args and **kwargs supplied for this function are directly passed to func. Also, the current contextvars.Context is propagated, allowing context variables from the event loop thread to be accessed in the separate thread.

Return a coroutine that can be awaited to get the eventual result of func.

This coroutine function is primarily intended to be used for executing IO-bound functions/methods that would otherwise block the event loop if they were run in the main thread. For example:

def blocking_io():
    print(f"start blocking_io at {time.strftime('%X')}")
    # Note that time.sleep() can be replaced with any blocking
    # IO-bound operation, such as file operations.
    time.sleep(1)
    print(f"blocking_io complete at {time.strftime('%X')}")

async def main():
    print(f"started main at {time.strftime('%X')}")

    await asyncio.gather(
        asyncio.to_thread(blocking_io),
        asyncio.sleep(1))

    print(f"finished main at {time.strftime('%X')}")


asyncio.run(main())

# Expected output:
#
# started main at 19:50:53
# start blocking_io at 19:50:53
# blocking_io complete at 19:50:54
# finished main at 19:50:54

Directly calling blocking_io() in any coroutine would block the event loop for its duration, resulting in an additional 1 second of run time. Instead, by using asyncio.to_thread(), we can run it in a separate thread without blocking the

---
