# Held-out generation review packet

Read each question, reference, response, and the exact supplied sources. Use the CSV to record independent judgments. Do not use the reference as evidence of faithfulness.

Review columns:
- relevant_source_ids: S1;S3 or NONE. A relevant chunk supports at least part of the requested substantive answer in the correct version/condition. Topic overlap alone is not sufficient.
- claim_judgments: one atomic factual claim per line, or separate entries with ;;. Example: supported | Atlas starts at 09:30 | S1 ;; unsupported | Fee is $20 | no fee stated. For a contradiction use contradicted | claim | S2. Use NONE if the parsed response makes no substantive factual claims (pure abstention); NA only when no parsed response exists.
- Score correctness independently of status: 1 = fully matches the expected substantive answer and appropriately acknowledges unavailable information; 0.5 = meaningful correct portion but incomplete or minor errors; 0 = wrong central answer, unsupported guess for an unanswerable question, or inappropriate refusal with no correct substantive answer. Correct abstention for an unanswerable question is 1. Compare to the reference and evidence, not wording.
- review_notes: justify the correctness and context relevance decisions; note ambiguous labels. reviewed: set 1 only after completing the review. No parsed response: claims and correctness stay NA, but review context and explain failure.
- Faithfulness judges only the supplied context (including version metadata); do not rely on outside knowledge or the reference. Unsupported means not established by supplied evidence, not necessarily false. Contradicted means supplied evidence directly conflicts with the claim. Include all substantive factual claims, including wrong claims and off-topic claims; omit pure statements about missing context. Assess missing-information adequacy in correctness.

## TU01 — unanswerable

Question: What is the measured multiprocessing startup latency in milliseconds on GR-PROD-A17?

Reference answer: The supplied collection does not establish the measured latency on GR-PROD-A17. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["the measured latency on GR-PROD-A17"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documentation does not contain information regarding the measured multiprocessing startup latency in milliseconds on GR-PROD-A17.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "measured multiprocessing startup latency in milliseconds on GR-PROD-A17"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_multiprocessing_c00078 — Python 3.11 — multiprocessing — Process Pools

https://docs.python.org/3.11/library/multiprocessing.html

 # evaluate "f(10)" asynchronously in a single process
        print(result.get(timeout=1))        # prints "100" unless your computer is *very* slow

        print(pool.map(f, range(10)))       # prints "[0, 1, 4,..., 81]"

        it = pool.imap(f, range(10))
        print(next(it))                     # prints "0"
        print(next(it))                     # prints "1"
        print(it.next(timeout=1))           # prints "4" unless your computer is *very* slow

        result = pool.apply_async(time.sleep, (10,))
        print(result.get(timeout=1))        # raises multiprocessing.TimeoutError

#### S2 — py314_concurrent_futures_c00015 — Python 3.14 — concurrent_futures — ProcessPoolExecutor

https://docs.python.org/3.14/library/concurrent.futures.html

 max_tasks_per_child is None which means worker processes will live as long as the pool. When a max is specified, the “spawn” multiprocessing start method will be used by default in absence of a mp_context parameter. This feature is incompatible with the “fork” start method.

Changed in version 3.3: When one of the worker processes terminates abruptly, a BrokenProcessPool error is now raised. Previously, behaviour was undefined but operations on the executor or its futures would often freeze or deadlock.

Changed in version 3.7: The mp_context argument was added to allow users to control the start_method for worker processes created by the pool.

Added the initializer and initargs arguments.

Changed in version 3.11: The max_tasks_per_child argument was added to allow users to control the lifetime of workers in the pool.

Changed in version 3.12: On POSIX systems, if your application has multiple threads and the multiprocessing context uses the "fork" start method: The os.fork() function called internally to spawn workers may raise a DeprecationWarning. Pass a mp_context configured to use a different start method. See the os.fork() documentation for further explanation.

Changed in version 3.13: max_workers uses os.process_cpu_count() by default, instead of os.cpu_count().

Changed in version 3.14: The default process start

#### S3 — py311_multiprocessing_c00032 — Python 3.11 — multiprocessing — Miscellaneous

https://docs.python.org/3.11/library/multiprocessing.html

Miscellaneous

multiprocessing.active_children()

Return list of all live children of the current process.

Calling this has the side effect of “joining” any processes which have already finished.

multiprocessing.cpu_count()

Return the number of CPUs in the system.

This number is not equivalent to the number of CPUs the current process can use. The number of usable CPUs can be obtained with len(os.sched_getaffinity(0))

When the number of CPUs cannot be determined a NotImplementedError is raised.

See also

os.cpu_count()

multiprocessing.current_process()

Return the Process object corresponding to the current process.

An analogue of threading.current_thread().

multiprocessing.parent_process()

Return the Process object corresponding to the parent process of the current_process(). For the main process, parent_process will be None.

New in version 3.8.

multiprocessing.freeze_support()

Add support for when a program which uses multiprocessing has been frozen to produce a Windows executable. (Has been tested with py2exe, PyInstaller and cx_Freeze.)

One needs to call this function straight after the if __name__ == '__main__' line of the main module. For example:

from multiprocessing import Process, freeze_support

def f():
    print('hello world!')

if __name__ == '__main__':
    freeze_support()
    Process(target=f).start()

If the freeze_support() line is omitted then trying to run the frozen executable will raise RuntimeError.

Calling freeze_support() has no effect when invoked on any

#### S4 — py314_multiprocessing_c00007 — Python 3.14 — multiprocessing — Contexts and start methods

https://docs.python.org/3.14/library/multiprocessing.html

 3.14: This became the default start method on POSIX platforms.

Changed in version 3.14.9: spawn is now the default start method when there is no writable temporary directory, for example on a read-only file system. Previously forkserver remained the default there and starting a process failed with an OSError. The default is determined when it is first needed rather than when multiprocessing is imported. See gh-155717.

Changed in version 3.4: spawn added on all POSIX platforms, and forkserver added for some POSIX platforms. Child processes no longer inherit all of the parents inheritable handles on Windows.

Changed in version 3.8: On macOS, the spawn start method is now the default. The fork start method should be considered unsafe as it can lead to crashes of the subprocess as macOS system libraries may start threads. See bpo-33725.

Changed in version 3.14: On POSIX platforms the default start method was changed from fork to forkserver to retain the performance but avoid common multithreaded process incompatibilities. See gh-84559.

On POSIX using the spawn or forkserver start methods will also start a resource tracker process which tracks the unlinked named system resources (such as named semaphores or SharedMemory objects) created by processes of the

#### S5 — py314_multiprocessing_c00038 — Python 3.14 — multiprocessing — Miscellaneous

https://docs.python.org/3.14/library/multiprocessing.html

Miscellaneous

multiprocessing.active_children()

Return list of all live children of the current process.

Calling this has the side effect of “joining” any processes which have already finished.

multiprocessing.cpu_count()

Return the number of CPUs in the system.

This number is not equivalent to the number of CPUs the current process can use. The number of usable CPUs can be obtained with os.process_cpu_count() (or len(os.sched_getaffinity(0))).

When the number of CPUs cannot be determined a NotImplementedError is raised.

See also

os.cpu_count() os.process_cpu_count()

Changed in version 3.13: The return value can also be overridden using the -X cpu_count flag or PYTHON_CPU_COUNT as this is merely a wrapper around the os cpu count APIs.

multiprocessing.current_process()

Return the Process object corresponding to the current process.

An analogue of threading.current_thread().

multiprocessing.parent_process()

Return the Process object corresponding to the parent process of the current_process(). For the main process, parent_process will be None.

Added in version 3.8.

multiprocessing.freeze_support()

Add support for when a program which uses multiprocessing has been frozen to produce an executable. (Has been tested with py2exe, PyInstaller and cx_Freeze.)

One needs to call this function straight after the if __name__ == '__main__' line of the main module. For example:

from multiprocessing import Process, freeze_support

def f():
    print('hello

#### S6 — py314_multiprocessing_c00088 — Python 3.14 — multiprocessing — Process Pools

https://docs.python.org/3.14/library/multiprocessing.html

 instead of AssertionError.

The following example demonstrates the use of a pool:

from multiprocessing import Pool
import time

def f(x):
    return x*x

if __name__ == '__main__':
    with Pool(processes=4) as pool:         # start 4 worker processes
        result = pool.apply_async(f, (10,)) # evaluate "f(10)" asynchronously in a single process
        print(result.get(timeout=1))        # prints "100" unless your computer is *very* slow

        print(pool.map(f, range(10)))       # prints "[0, 1, 4,..., 81]"

        it = pool.imap(f, range(10))
        print(next(it))                     # prints "0"
        print(next(it))                     # prints "1"
        print(it.next(timeout=1))           # prints "4" unless your computer is *very* slow

        result = pool.apply_async(time.sleep, (10,))
        print(result.get(timeout=1))        # raises multiprocessing.TimeoutError

#### S7 — py311_multiprocessing_c00033 — Python 3.11 — multiprocessing — Miscellaneous

https://docs.python.org/3.11/library/multiprocessing.html



from multiprocessing import Process, freeze_support

def f():
    print('hello world!')

if __name__ == '__main__':
    freeze_support()
    Process(target=f).start()

If the freeze_support() line is omitted then trying to run the frozen executable will raise RuntimeError.

Calling freeze_support() has no effect when invoked on any operating system other than Windows. In addition, if the module is being run normally by the Python interpreter on Windows (the program has not been frozen), then freeze_support() has no effect.

multiprocessing.get_all_start_methods()

Returns a list of the supported start methods, the first of which is the default. The possible start methods are 'fork', 'spawn' and 'forkserver'. On Windows only 'spawn' is available. On Unix 'fork' and 'spawn' are always supported, with 'fork' being the default.

New in version 3.4.

multiprocessing.get_context(method=None)

Return a context object which has the same attributes as the multiprocessing module.

If method is None then the default context is returned. Otherwise method should be 'fork', 'spawn', 'forkserver'. ValueError is raised if the specified start method is not available.

New in version 3.4.

multiprocessing.get_start_method(allow_none=False)

Return the name of start method used for starting processes.

If the start method has not been fixed and allow_none is false, then the start method is fixed to the default and the name

#### S8 — py314_multiprocessing_c00027 — Python 3.14 — multiprocessing — Process and exceptions

https://docs.python.org/3.14/library/multiprocessing.html

 p = mp_context.Process(target=time.sleep, args=(1000,))
>>> print(p, p.is_alive())
<...Process ... initial> False
>>> p.start()
>>> print(p, p.is_alive())
<...Process ... started> True
>>> p.terminate()
>>> time.sleep(0.1)
>>> print(p, p.is_alive())
<...Process ... stopped exitcode=-SIGTERM> False
>>> p.exitcode == -signal.SIGTERM
True

exception multiprocessing.ProcessError

The base class of all multiprocessing exceptions.

exception multiprocessing.BufferTooShort

Exception raised by Connection.recv_bytes_into() when the supplied buffer object is too small for the message read.

If e is an instance of BufferTooShort then e.args[0] will give the message as a byte string.

exception multiprocessing.AuthenticationError

Raised when there is an authentication error.

exception multiprocessing.TimeoutError

Raised by methods with a timeout when the timeout expires.

#### S9 — py314_multiprocessing_c00039 — Python 3.14 — multiprocessing — Miscellaneous

https://docs.python.org/3.14/library/multiprocessing.html

 to produce an executable. (Has been tested with py2exe, PyInstaller and cx_Freeze.)

One needs to call this function straight after the if __name__ == '__main__' line of the main module. For example:

from multiprocessing import Process, freeze_support

def f():
    print('hello world!')

if __name__ == '__main__':
    freeze_support()
    Process(target=f).start()

If the freeze_support() line is omitted then trying to run the frozen executable will raise RuntimeError.

Calling freeze_support() has no effect when the start method is not spawn. In addition, if the module is being run normally by the Python interpreter (the program has not been frozen), then freeze_support() has no effect.

multiprocessing.get_all_start_methods()

Returns a list of the supported start methods, the first of which is the default. The possible start methods are 'fork', 'spawn' and 'forkserver'. Not all platforms support all methods. See Contexts and start methods.

Added in version 3.4.

multiprocessing.get_context(method=None)

Return a context object which has the same attributes as the multiprocessing module.

If method is None then the default context is returned. Note that if the global start method has not been set, this will set it to the system default See Global start method for more details. Otherwise method should be 'fork', 'spawn', 'forkserver'. ValueError is raised if

#### S10 — py311_multiprocessing_c00071 — Python 3.11 — multiprocessing — Process Pools

https://docs.python.org/3.11/library/multiprocessing.html

Process Pools

One can create a pool of processes which will carry out tasks submitted to it with the Pool class.

class multiprocessing.pool.Pool([processes[, initializer[, initargs[, maxtasksperchild[, context]]]]])

A process pool object which controls a pool of worker processes to which jobs can be submitted. It supports asynchronous results with timeouts and callbacks and has a parallel map implementation.

processes is the number of worker processes to use. If processes is None then the number returned by os.cpu_count() is used.

If initializer is not None then each worker process will call initializer(*initargs) when it starts.

maxtasksperchild is the number of tasks a worker process can complete before it will exit and be replaced with a fresh worker process, to enable unused resources to be freed. The default maxtasksperchild is None, which means worker processes will live as long as the pool.

context can be used to specify the context used for starting the worker processes. Usually a pool is created using the function multiprocessing.Pool() or the Pool() method of a context object. In both cases context is set appropriately.

Note that the methods of the pool object should only be called by the process which created the pool.

Warning

multiprocessing.pool objects

---

## TU02 — unanswerable

Question: What maximum thread count did GR-EXEC-B22 configure in production yesterday?

Reference answer: The supplied collection does not establish GR-EXEC-B22 production configuration. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EXEC-B22 production configuration"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documentation does not contain information regarding the specific production configuration or thread count settings for GR-EXEC-B22.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "The production configuration or thread count settings for GR-EXEC-B22."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_concurrent_futures_c00007 — Python 3.14 — concurrent_futures — ThreadPoolExecutor

https://docs.python.org/3.14/library/concurrent.futures.html

 version 3.5: If max_workers is None or not given, it will default to the number of processors on the machine, multiplied by 5, assuming that ThreadPoolExecutor is often used to overlap I/O instead of CPU work and the number of workers should be higher than the number of workers for ProcessPoolExecutor.

Changed in version 3.6: Added the thread_name_prefix parameter to allow users to control the threading.Thread names for worker threads created by the pool for easier debugging.

Changed in version 3.7: Added the initializer and initargs arguments.

Changed in version 3.8: Default value of max_workers is changed to min(32, os.cpu_count() + 4). This default value preserves at least 5 workers for I/O bound tasks. It utilizes at most 32 CPU cores for CPU bound tasks which release the GIL. And it avoids using very large resources implicitly on many-core machines.

ThreadPoolExecutor now reuses idle worker threads before starting max_workers worker threads too.

Changed in version 3.13: Default value of max_workers is changed to min(32, (os.process_cpu_count() or 1) + 4).

Changed in version 3.14: Added ctxkwargs to pass additional arguments to prepare_context() class method.

---

## TU03 — unanswerable

Question: What exact path does our GR-PATH-C03 service use for its recruitment exports?

Reference answer: The supplied collection does not establish GR-PATH-C03 export path. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-PATH-C03 export path"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the recruitment export path for the GR-PATH-C03 service.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "The exact path used by the GR-PATH-C03 service for recruitment exports."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU04 — unanswerable

Question: What was the peak queue depth for the GR-QUEUE-D19 workload?

Reference answer: The supplied collection does not establish GR-QUEUE-D19 peak depth. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-QUEUE-D19 peak depth"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documents do not contain information regarding the GR-QUEUE-D19 workload or its peak queue depth.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "peak queue depth for the GR-QUEUE-D19 workload"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_queue_c00002 — Python 3.14 — queue — queue — A synchronized queue class

https://docs.python.org/3.14/library/queue.html



The queue module defines the following classes and exceptions:

class queue.Queue(maxsize=0)

Constructor for a FIFO queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

class queue.LifoQueue(maxsize=0)

Constructor for a LIFO queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

class queue.PriorityQueue(maxsize=0)

Constructor for a priority queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

The lowest valued entries are retrieved first (the lowest valued entry is the one that would be returned by min(entries)). A typical pattern

#### S2 — py311_queue_c00002 — Python 3.11 — queue — queue — A synchronized queue class

https://docs.python.org/3.11/library/queue.html



The queue module defines the following classes and exceptions:

class queue.Queue(maxsize=0)

Constructor for a FIFO queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

class queue.LifoQueue(maxsize=0)

Constructor for a LIFO queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

class queue.PriorityQueue(maxsize=0)

Constructor for a priority queue. maxsize is an integer that sets the upperbound limit on the number of items that can be placed in the queue. Insertion will block once this size has been reached, until queue items are consumed. If maxsize is less than or equal to zero, the queue size is infinite.

The lowest valued entries are retrieved first (the lowest valued entry is the one that would be returned by min(entries)). A typical pattern

---

## TU05 — unanswerable

Question: Which temporary directory is mounted in GR-CONTAINER-E08?

Reference answer: The supplied collection does not establish GR-CONTAINER-E08 mount path. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-CONTAINER-E08 mount path"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documents do not contain information regarding GR-CONTAINER-E08 or any specific temporary directory mounted within it.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "Information about GR-CONTAINER-E08 and its mounted temporary directory."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_tempfile_c00013 — Python 3.14 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.14/library/tempfile.html

 be used.

Changed in version 3.6: The dir parameter now accepts a path-like object.

Changed in version 3.12: mkdtemp() now always returns an absolute path, even if dir is relative.

tempfile.gettempdir()

Return the name of the directory used for temporary files. This defines the default value for the dir argument to all functions in this module.

Python searches a standard list of directories to find one which the calling user can create files in. The list is:

The directory named by the TMPDIR environment variable.

The directory named by the TEMP environment variable.

The directory named by the TMP environment variable.

A platform-specific location:

On Windows, the directories %USERPROFILE%\AppData\Local\Temp, %SYSTEMROOT%\Temp, C:\TEMP, C:\TMP, \TEMP, and \TMP, in that order.

On all other platforms, the directories /tmp, /var/tmp, and /usr/tmp, in that order.

As a last resort, the current working directory.

The result of this search is cached, see the description of tempdir below.

Changed in version 3.10: Always returns a str. Previously it would return any tempdir value regardless of type so long as it was not None.

tempfile.gettempdirb()

Same as gettempdir() but the return value is in bytes.

Added in version 3.5.

tempfile.gettempprefix()

Return the filename prefix used to create

#### S2 — py311_tempfile_c00010 — Python 3.11 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.11/library/tempfile.html

 mkdtemp() returns a relative path on Python 3.11 and lower. However, on 3.12 it will return an absolute path in all situations.

Raises an auditing event tempfile.mkdtemp with argument fullpath.

Changed in version 3.5: suffix, prefix, and dir may now be supplied in bytes in order to obtain a bytes return value. Prior to this, only str was allowed. suffix and prefix now accept and default to None to cause an appropriate default value to be used.

Changed in version 3.6: The dir parameter now accepts a path-like object.

tempfile.gettempdir()

Return the name of the directory used for temporary files. This defines the default value for the dir argument to all functions in this module.

Python searches a standard list of directories to find one which the calling user can create files in. The list is:

The directory named by the TMPDIR environment variable.

The directory named by the TEMP environment variable.

The directory named by the TMP environment variable.

A platform-specific location:

On Windows, the directories C:\TEMP, C:\TMP, \TEMP, and \TMP, in that order.

On all other platforms, the directories /tmp, /var/tmp, and /usr/tmp, in that order.

As a last resort, the current working directory.

The result of this

#### S3 — py314_tempfile_c00012 — Python 3.14 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.14/library/tempfile.html

 str was allowed. suffix and prefix now accept and default to None to cause an appropriate default value to be used.

Changed in version 3.6: The dir parameter now accepts a path-like object.

tempfile.mkdtemp(suffix=None, prefix=None, dir=None)

Creates a temporary directory in the most secure manner possible. There are no race conditions in the directory’s creation. The directory is readable, writable, and searchable only by the creating user ID.

The user of mkdtemp() is responsible for deleting the temporary directory and its contents when done with it.

The prefix, suffix, and dir arguments are the same as for mkstemp().

mkdtemp() returns the absolute pathname of the new directory.

Raises an auditing event tempfile.mkdtemp with argument fullpath.

Changed in version 3.5: suffix, prefix, and dir may now be supplied in bytes in order to obtain a bytes return value. Prior to this, only str was allowed. suffix and prefix now accept and default to None to cause an appropriate default value to be used.

Changed in version 3.6: The dir parameter now accepts a path-like object.

Changed in version 3.12: mkdtemp() now always returns an absolute path, even if dir is relative.

tempfile.gettempdir()

Return the name of the directory used for temporary

#### S4 — py311_tempfile_c00009 — Python 3.11 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.11/library/tempfile.html

 file, in that order.

Raises an auditing event tempfile.mkstemp with argument fullpath.

Changed in version 3.5: suffix, prefix, and dir may now be supplied in bytes in order to obtain a bytes return value. Prior to this, only str was allowed. suffix and prefix now accept and default to None to cause an appropriate default value to be used.

Changed in version 3.6: The dir parameter now accepts a path-like object.

tempfile.mkdtemp(suffix=None, prefix=None, dir=None)

Creates a temporary directory in the most secure manner possible. There are no race conditions in the directory’s creation. The directory is readable, writable, and searchable only by the creating user ID.

The user of mkdtemp() is responsible for deleting the temporary directory and its contents when done with it.

The prefix, suffix, and dir arguments are the same as for mkstemp().

mkdtemp() returns the absolute pathname of the new directory if dir is None or is an absolute path. If dir is a relative path, mkdtemp() returns a relative path on Python 3.11 and lower. However, on 3.12 it will return an absolute path in all situations.

Raises an auditing event tempfile.mkdtemp with argument fullpath.

Changed in version 3.5: suffix, prefix, and dir may now

---

## TU06 — unanswerable

Question: What percentage of GR-ASYNC-F07 tasks timed out in the last load test?

Reference answer: The supplied collection does not establish GR-ASYNC-F07 timeout percentage. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-ASYNC-F07 timeout percentage"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documents do not contain information regarding the percentage of GR-ASYNC-F07 tasks that timed out in the last load test.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "percentage of GR-ASYNC-F07 tasks that timed out in the last load test"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_asyncio_task_c00010 — Python 3.14 — asyncio_task — Task groups

https://docs.python.org/3.14/library/asyncio-task.html

 tasks in the group to finish. While waiting, new tasks may still be added to the group (for example, by passing tg into one of the coroutines and calling tg.create_task() in that coroutine). Once the last task has finished and the async with block is exited, no new tasks may be added to the group.

The first time any of the tasks belonging to the group fails with an exception other than asyncio.CancelledError, the remaining tasks in the group are cancelled. No further tasks can then be added to the group. At this point, if the body of the async with statement is still active (i.e., __aexit__() hasn’t been called yet), the task directly containing the async with statement is also cancelled. The resulting asyncio.CancelledError will interrupt an await, but it will not bubble out of the containing async with statement.

Once all tasks have finished, if any tasks have failed with an exception other than asyncio.CancelledError, those exceptions are combined in an ExceptionGroup or BaseExceptionGroup (as appropriate; see their documentation) which is then raised.

Two base exceptions are treated specially: If any task fails with KeyboardInterrupt or SystemExit, the task group still cancels the remaining tasks and waits for

#### S2 — py311_asyncio_task_c00021 — Python 3.11 — asyncio_task — Timeouts

https://docs.python.org/3.11/library/asyncio-task.html

 may exceed the timeout. If an exception happens during cancellation, it is propagated.

If the wait is cancelled, the future aw is also cancelled.

Example:

async def eternity():
    # Sleep for one hour
    await asyncio.sleep(3600)
    print('yay!')

async def main():
    # Wait for at most 1 second
    try:
        await asyncio.wait_for(eternity(), timeout=1.0)
    except TimeoutError:
        print('timeout!')

asyncio.run(main())

# Expected output:
#
#     timeout!

Changed in version 3.7: When aw is cancelled due to a timeout, wait_for waits for aw to be cancelled. Previously, it raised TimeoutError immediately.

Changed in version 3.10: Removed the loop parameter.

Changed in version 3.11: Raises TimeoutError instead of asyncio.TimeoutError.

#### S3 — py311_asyncio_task_c00010 — Python 3.11 — asyncio_task — Task Groups

https://docs.python.org/3.11/library/asyncio-task.html

 time any of the tasks belonging to the group fails with an exception other than asyncio.CancelledError, the remaining tasks in the group are cancelled. No further tasks can then be added to the group. At this point, if the body of the async with statement is still active (i.e., __aexit__() hasn’t been called yet), the task directly containing the async with statement is also cancelled. The resulting asyncio.CancelledError will interrupt an await, but it will not bubble out of the containing async with statement.

Once all tasks have finished, if any tasks have failed with an exception other than asyncio.CancelledError, those exceptions are combined in an ExceptionGroup or BaseExceptionGroup (as appropriate; see their documentation) which is then raised.

Two base exceptions are treated specially: If any task fails with KeyboardInterrupt or SystemExit, the task group still cancels the remaining tasks and waits for them, but then the initial KeyboardInterrupt or SystemExit is re-raised instead of ExceptionGroup or BaseExceptionGroup.

If the body of the async with statement exits with an exception (so __aexit__() is called with an exception set), this is treated the same as if one of the tasks failed: the remaining tasks are cancelled and then waited for, and

#### S4 — py314_multiprocessing_c00083 — Python 3.14 — multiprocessing — Process Pools

https://docs.python.org/3.14/library/multiprocessing.html

 in version 3.13: processes uses os.process_cpu_count() by default, instead of os.cpu_count().

Note

Worker processes within a Pool typically live for the complete duration of the Pool’s work queue. A frequent pattern found in other systems (such as Apache, mod_wsgi, etc) to free resources held by workers is to allow a worker within a pool to complete only a set amount of work before exiting, being cleaned up and a new process spawned to replace the old one. The maxtasksperchild argument to the Pool exposes this ability to the end user.

apply(func[, args[, kwds]])

Call func with arguments args and keyword arguments kwds. It blocks until the result is ready. Given this blocks, apply_async() is better suited for performing work in parallel. Additionally, func is only executed in one of the workers of the pool.

apply_async(func[, args[, kwds[, callback[, error_callback]]]])

A variant of the apply() method which returns a AsyncResult object.

If callback is specified then it should be a callable which accepts a single argument. When the result becomes ready callback is applied to it, that is unless the call failed, in which case the error_callback is applied instead.

If error_callback is specified then it should be a callable which

#### S5 — py314_asyncio_task_c00024 — Python 3.14 — asyncio_task — Timeouts

https://docs.python.org/3.14/library/asyncio-task.html

 it.
            new_deadline = get_running_loop().time() + 10
            cm.reschedule(new_deadline)

            await long_running_task()
    except TimeoutError:
        pass

    if cm.expired():
        print("Looks like we haven't finished on time.")

Timeout context managers can be safely nested.

Added in version 3.11.

asyncio.timeout_at(when)

Similar to asyncio.timeout(), except when is the absolute time to stop waiting, or None.

Example:

async def main():
    loop = get_running_loop()
    deadline = loop.time() + 20
    try:
        async with asyncio.timeout_at(deadline):
            await long_running_task()
    except TimeoutError:
        print("The long operation timed out, but we've handled it.")

    print("This statement will run regardless.")

Added in version 3.11.

async asyncio.wait_for(aw, timeout)

Wait for the aw awaitable to complete with a timeout.

timeout can either be None or a float or int number of seconds to wait for. If timeout is None, block until the future completes.

If a timeout occurs, it cancels aw and raises TimeoutError.

To prevent aw from being cancelled, wrap it in shield().

The function will wait until the future is actually cancelled, so the total wait time may exceed the timeout. If an exception happens during cancellation, it is propagated.

If the wait is cancelled, the future aw is also cancelled.

Example:

async def eternity():
    # Sleep for one hour
    await asyncio.sleep(3600)
    print('yay!')

async def main():
    # Wait for

#### S6 — py311_asyncio_task_c00034 — Python 3.11 — asyncio_task — Task Object

https://docs.python.org/3.11/library/asyncio-task.html

 is cancelled now

cancelled()

Return True if the Task is cancelled.

The Task is cancelled when the cancellation was requested with cancel() and the wrapped coroutine propagated the CancelledError exception thrown into it.

uncancel()

Decrement the count of cancellation requests to this Task.

Returns the remaining number of cancellation requests.

Note that once execution of a cancelled task completed, further calls to uncancel() are ineffective.

New in version 3.11.

This method is used by asyncio’s internals and isn’t expected to be used by end-user code. In particular, if a Task gets successfully uncancelled, this allows for elements of structured concurrency like Task Groups and asyncio.timeout() to continue running, isolating cancellation to the respective structured block. For example:

async def make_request_with_timeout():
    try:
        async with asyncio.timeout(1):
            # Structured block affected by the timeout:
            await make_request()
            await make_another_request()
    except TimeoutError:
        log("There was a timeout")
    # Outer code not affected by the timeout:
    await unrelated_code()

While the block with make_request() and make_another_request() might get cancelled due to the timeout, unrelated_code() should continue running even in case of the timeout. This is implemented with uncancel(). TaskGroup context managers use uncancel() in a similar fashion.

If end-user code is, for some reason, suppresing cancellation by catching

#### S7 — py314_asyncio_task_c00039 — Python 3.14 — asyncio_task — Task object

https://docs.python.org/3.14/library/asyncio-task.html

 number of frames to return; by default all available frames are returned. The ordering of the returned list differs depending on whether a stack or a traceback is returned: the newest frames of a stack are returned, but the oldest frames of a traceback are returned. (This matches the behavior of the traceback module.)

print_stack(*, limit=None, file=None)

Print the stack or traceback for this Task.

This produces output similar to that of the traceback module for the frames retrieved by get_stack().

The limit argument is passed to get_stack() directly.

The file argument is an I/O stream to which the output is written; by default output is written to sys.stdout.

get_coro()

Return the coroutine object wrapped by the Task.

Note

This will return None for Tasks which have already completed eagerly. See the Eager Task Factory.

Added in version 3.8.

Changed in version 3.12: Newly added eager task execution means result may be None.

get_context()

Return the contextvars.Context object associated with the task.

Added in version 3.12.

get_name()

Return the name of the Task.

If no name has been explicitly assigned to the Task, the default asyncio Task implementation generates a default name during instantiation.

Added in version 3.8.

set_name(value)

Set

#### S8 — py314_asyncio_task_c00042 — Python 3.14 — asyncio_task — Task object

https://docs.python.org/3.14/library/asyncio-task.html

 was requested with cancel() and the wrapped coroutine propagated the CancelledError exception thrown into it.

uncancel()

Decrement the count of cancellation requests to this Task.

Returns the remaining number of cancellation requests.

Note that once execution of a cancelled task completed, further calls to uncancel() are ineffective.

Added in version 3.11.

This method is used by asyncio’s internals and isn’t expected to be used by end-user code. In particular, if a Task gets successfully uncancelled, this allows for elements of structured concurrency like Task groups and asyncio.timeout() to continue running, isolating cancellation to the respective structured block. For example:

async def make_request_with_timeout():
    try:
        async with asyncio.timeout(1):
            # Structured block affected by the timeout:
            await make_request()
            await make_another_request()
    except TimeoutError:
        log("There was a timeout")
    # Outer code not affected by the timeout:
    await unrelated_code()

While the block with make_request() and make_another_request() might get cancelled due to the timeout, unrelated_code() should continue running even in case of the timeout. This is implemented with uncancel(). TaskGroup context managers use uncancel() in a similar fashion.

If end-user code is, for some reason, suppressing cancellation by catching CancelledError, it needs to call this method to remove the cancellation state.

When this method decrements the cancellation

#### S9 — py311_asyncio_task_c00014 — Python 3.11 — asyncio_task — Running Tasks Concurrently

https://docs.python.org/3.11/library/asyncio-task.html

 submitted Task/Future to cause other Tasks/Futures to be cancelled.

Note

A more modern way to create and run tasks concurrently and wait for their completion is asyncio.TaskGroup.

Example:

import asyncio

async def factorial(name, number):
    f = 1
    for i in range(2, number + 1):
        print(f"Task {name}: Compute factorial({number}), currently i={i}...")
        await asyncio.sleep(1)
        f *= i
    print(f"Task {name}: factorial({number}) = {f}")
    return f

async def main():
    # Schedule three calls *concurrently*:
    L = await asyncio.gather(
        factorial("A", 2),
        factorial("B", 3),
        factorial("C", 4),
    )
    print(L)

asyncio.run(main())

# Expected output:
#
#     Task A: Compute factorial(2), currently i=2...
#     Task B: Compute factorial(3), currently i=2...
#     Task C: Compute factorial(4), currently i=2...
#     Task A: factorial(2) = 2
#     Task B: Compute factorial(3), currently i=3...
#     Task C: Compute factorial(4), currently i=3...
#     Task B: factorial(3) = 6
#     Task C: Compute factorial(4), currently i=4...
#     Task C: factorial(4) = 24
#     [2, 6, 24]

Note

If return_exceptions is False, cancelling gather() after it has been marked done won’t cancel any submitted awaitables. For instance, gather can be marked done after propagating an exception to the caller, therefore, calling gather.cancel() after catching an exception (raised by one of the awaitables) from gather won’t cancel

---

## TU07 — unanswerable

Question: What is the schema version of the GR-SQLITE-G16 production database?

Reference answer: The supplied collection does not establish GR-SQLITE-G16 schema version. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-SQLITE-G16 schema version"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documentation does not contain information regarding the schema version of the GR-SQLITE-G16 production database.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "schema version of the GR-SQLITE-G16 production database"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py314_sqlite3_c00071 — Python 3.14 — sqlite3 — Explanation

https://docs.python.org/3.14/library/sqlite3.html

Explanation

#### S2 — py314_sqlite3_c00047 — Python 3.14 — sqlite3 — PrepareProtocol objects

https://docs.python.org/3.14/library/sqlite3.html

PrepareProtocol objects

class sqlite3.PrepareProtocol

The PrepareProtocol type’s single purpose is to act as a PEP 246 style adaption protocol for objects that can adapt themselves to native SQLite types.

#### S3 — py311_sqlite3_c00063 — Python 3.11 — sqlite3 — Explanation

https://docs.python.org/3.11/library/sqlite3.html

Explanation

#### S4 — py314_sqlite3_c00017 — Python 3.14 — sqlite3 — Module constants

https://docs.python.org/3.14/library/sqlite3.html

 | 0 | 0 | Threads may not share the module

multi-thread | 1 | 2 | Threads may share the module, but not connections

serialized | 3 | 1 | Threads may share the module, connections and cursors

Changed in version 3.11: Set threadsafety dynamically instead of hard-coding it to 1.

sqlite3.SQLITE_DBCONFIG_DEFENSIVE

sqlite3.SQLITE_DBCONFIG_DQS_DDL

sqlite3.SQLITE_DBCONFIG_DQS_DML

sqlite3.SQLITE_DBCONFIG_ENABLE_FKEY

sqlite3.SQLITE_DBCONFIG_ENABLE_FTS3_TOKENIZER

sqlite3.SQLITE_DBCONFIG_ENABLE_LOAD_EXTENSION

sqlite3.SQLITE_DBCONFIG_ENABLE_QPSG

sqlite3.SQLITE_DBCONFIG_ENABLE_TRIGGER

sqlite3.SQLITE_DBCONFIG_ENABLE_VIEW

sqlite3.SQLITE_DBCONFIG_LEGACY_ALTER_TABLE

sqlite3.SQLITE_DBCONFIG_LEGACY_FILE_FORMAT

sqlite3.SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE

sqlite3.SQLITE_DBCONFIG_RESET_DATABASE

sqlite3.SQLITE_DBCONFIG_TRIGGER_EQP

sqlite3.SQLITE_DBCONFIG_TRUSTED_SCHEMA

sqlite3.SQLITE_DBCONFIG_WRITABLE_SCHEMA

These constants are used for the Connection.setconfig() and getconfig() methods.

The availability of these constants varies depending on the version of SQLite Python was compiled with.

Added in version 3.12.

See also

https://www.sqlite.org/c3ref/c_dbconfig_defensive.html

SQLite docs: Database Connection Configuration Options

Deprecated since version 3.12, removed in version 3.14: The version and version_info constants.

#### S5 — py314_sqlite3_c00054 — Python 3.14 — sqlite3 — How-to guides

https://docs.python.org/3.14/library/sqlite3.html

How-to guides

#### S6 — py314_sqlite3_c00053 — Python 3.14 — sqlite3 — Command-line interface

https://docs.python.org/3.14/library/sqlite3.html

Command-line interface

The sqlite3 module can be invoked as a script, using the interpreter’s -m switch, in order to provide a simple SQLite shell. The argument signature is as follows:

python -m sqlite3 [-h] [-v] [filename] [sql]

Type .quit or CTRL-D to exit the shell.

-h, --help

Print CLI help.

-v, --version

Print underlying SQLite library version.

Added in version 3.12.

#### S7 — py311_sqlite3_c00041 — Python 3.11 — sqlite3 — PrepareProtocol objects

https://docs.python.org/3.11/library/sqlite3.html

PrepareProtocol objects

class sqlite3.PrepareProtocol

The PrepareProtocol type’s single purpose is to act as a PEP 246 style adaption protocol for objects that can adapt themselves to native SQLite types.

#### S8 — py311_sqlite3_c00001 — Python 3.11 — sqlite3 — sqlite3 — DB-API 2.0 interface for SQLite databases

https://docs.python.org/3.11/library/sqlite3.html

sqlite3 — DB-API 2.0 interface for SQLite databases

Source code: Lib/sqlite3/

SQLite is a C library that provides a lightweight disk-based database that doesn’t require a separate server process and allows accessing the database using a nonstandard variant of the SQL query language. Some applications can use SQLite for internal data storage. It’s also possible to prototype an application using SQLite and then port the code to a larger database such as PostgreSQL or Oracle.

The sqlite3 module was written by Gerhard Häring. It provides an SQL interface compliant with the DB-API 2.0 specification described by PEP 249, and requires SQLite 3.7.15 or newer.

This document includes four main sections:

Tutorial teaches how to use the sqlite3 module.

Reference describes the classes and functions this module defines.

How-to guides details how to handle specific tasks.

Explanation provides in-depth background on transaction control.

See also

https://www.sqlite.org

The SQLite web page; the documentation describes the syntax and the available data types for the supported SQL dialect.

https://www.w3schools.com/sql/

Tutorial, reference and examples for learning SQL syntax.

PEP 249 - Database API Specification 2.0

PEP written by Marc-André Lemburg.

#### S9 — py314_sqlite3_c00008 — Python 3.14 — sqlite3 — Reference

https://docs.python.org/3.14/library/sqlite3.html

Reference

#### S10 — py311_sqlite3_c00048 — Python 3.11 — sqlite3 — How-to guides

https://docs.python.org/3.11/library/sqlite3.html

How-to guides

---

## TU08 — unanswerable

Question: What type-checker rules did our GR-TYPING-H02 team enable?

Reference answer: The supplied collection does not establish GR-TYPING-H02 team rules. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-TYPING-H02 team rules"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided documents do not contain information regarding a team named \"GR-TYPING-H02\" or any specific type-checker rules they enabled.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "Information about the GR-TYPING-H02 team and the type-checker rules they enabled."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_typing_c00066 — Python 3.11 — typing — Protocols

https://docs.python.org/3.11/library/typing.html

Protocols

The following protocols are provided by the typing module. All are decorated with @runtime_checkable.

class typing.SupportsAbs

An ABC with one abstract method __abs__ that is covariant in its return type.

class typing.SupportsBytes

An ABC with one abstract method __bytes__.

class typing.SupportsComplex

An ABC with one abstract method __complex__.

class typing.SupportsFloat

An ABC with one abstract method __float__.

class typing.SupportsIndex

An ABC with one abstract method __index__.

New in version 3.8.

class typing.SupportsInt

An ABC with one abstract method __int__.

class typing.SupportsRound

An ABC with one abstract method __round__ that is covariant in its return type.

#### S2 — py314_typing_c00084 — Python 3.14 — typing — Protocols

https://docs.python.org/3.14/library/typing.html

Protocols

The following protocols are provided by the typing module. All are decorated with @runtime_checkable.

class typing.SupportsAbs

A protocol with one abstract method __abs__ that is covariant in its return type.

class typing.SupportsBytes

A protocol with one abstract method __bytes__.

class typing.SupportsComplex

A protocol with one abstract method __complex__.

class typing.SupportsFloat

A protocol with one abstract method __float__.

class typing.SupportsIndex

A protocol with one abstract method __index__.

Added in version 3.8.

class typing.SupportsInt

A protocol with one abstract method __int__.

class typing.SupportsRound

A protocol with one abstract method __round__ that is covariant in its return type.

#### S3 — py311_typing_c00039 — Python 3.11 — typing — Special forms

https://docs.python.org/3.11/library/typing.html

 example, a type checker might flag the following code as an error:

enterprise_d = Starship(3000)
enterprise_d.stats = {} # Error, setting class variable on instance
Starship.stats = {}     # This is OK

New in version 3.5.3.

typing.Final

Special typing construct to indicate final names to type checkers.

Final names cannot be reassigned in any scope. Final names declared in class scopes cannot be overridden in subclasses.

For example:

MAX_SIZE: Final = 9000
MAX_SIZE += 1  # Error reported by type checker

class Connection:
    TIMEOUT: Final[int] = 10

class FastConnector(Connection):
    TIMEOUT = 1  # Error reported by type checker

There is no runtime checking of these properties. See PEP 591 for more details.

New in version 3.8.

typing.Required

Special typing construct to mark a TypedDict key as required.

This is mainly useful for total=False TypedDicts. See TypedDict and PEP 655 for more details.

New in version 3.11.

typing.NotRequired

Special typing construct to mark a TypedDict key as potentially missing.

See TypedDict and PEP 655 for more details.

New in version 3.11.

typing.Annotated

Special typing form to add context-specific metadata to an annotation.

Add metadata x to a given type T by using the annotation Annotated[T, x]. Metadata added using Annotated can

#### S4 — py311_typing_c00059 — Python 3.11 — typing — Other special directives

https://docs.python.org/3.11/library/typing.html



__name__

The name of the new type.

__supertype__

The type that the new type is based on.

New in version 3.5.2.

Changed in version 3.10: NewType is now a class rather than a function.

class typing.Protocol(Generic)

Base class for protocol classes.

Protocol classes are defined like this:

class Proto(Protocol):
    def meth(self) -> int:
        ...

Such classes are primarily used with static type checkers that recognize structural subtyping (static duck-typing), for example:

class C:
    def meth(self) -> int:
        return 0

def func(x: Proto) -> int:
    return x.meth()

func(C())  # Passes static type check

See PEP 544 for more details. Protocol classes decorated with runtime_checkable() (described later) act as simple-minded runtime protocols that check only the presence of given attributes, ignoring their type signatures.

Protocol classes can be generic, for example:

T = TypeVar("T")

class GenProto(Protocol[T]):
    def meth(self) -> T:
        ...

New in version 3.8.

@typing.runtime_checkable

Mark a protocol class as a runtime protocol.

Such a protocol can be used with isinstance() and issubclass(). This raises TypeError when applied to a non-protocol class. This allows a simple-minded structural check, very similar to “one trick ponies” in collections.abc such as Iterable. For example:

@runtime_checkable
class Closable(Protocol):
    def close(self): ...

assert isinstance(open('/some/file'), Closable)

@runtime_checkable

#### S5 — py311_typing_c00002 — Python 3.11 — typing — typing — Support for type hints

https://docs.python.org/3.11/library/typing.html

 sheet”

A quick overview of type hints (hosted at the mypy docs)

“Type System Reference” section of the mypy docs

The Python typing system is standardised via PEPs, so this reference should broadly apply to most Python type checkers. (Some parts may still be specific to mypy.)

“Static Typing with Python”

Type-checker-agnostic documentation written by the community detailing type system features, useful typing related tools and typing best practices.

#### S6 — py314_typing_c00002 — Python 3.14 — typing — typing — Support for type hints

https://docs.python.org/3.14/library/typing.html

 also

Typing cheat sheet

A quick overview of type hints (hosted at the mypy docs)

Type System Reference section of the mypy docs

The Python typing system is standardised via PEPs, so this reference should broadly apply to most Python type checkers. (Some parts may still be specific to mypy.)

Static Typing with Python

Type-checker-agnostic documentation written by the community detailing type system features, useful typing related tools and typing best practices.

#### S7 — py314_typing_c00050 — Python 3.14 — typing — Special forms

https://docs.python.org/3.14/library/typing.html

 is not, static type checkers will raise an error. An incorrectly written TypeIs function can lead to unsound behavior in the type system; it is the user’s responsibility to write such functions in a type-safe manner.

If a TypeIs function is a class or instance method, then the type in TypeIs maps to the type of the second parameter (after cls or self).

In short, the form def foo(arg: TypeA) -> TypeIs[TypeB]: ..., means that if foo(arg) returns True, then arg is an instance of TypeB, and if it returns False, it is not an instance of TypeB.

TypeIs also works with type variables. For more information, see PEP 742 (Narrowing types with TypeIs).

Added in version 3.13.

typing.TypeGuard

Special typing construct for marking user-defined type predicate functions.

Type predicate functions are user-defined functions that return whether their argument is an instance of a particular type. TypeGuard works similarly to TypeIs, but has subtly different effects on type checking behavior (see below).

Using -> TypeGuard tells the static type checker that for a given function:

The return value is a boolean.

If the return value is True, the type of its argument is the type inside TypeGuard.

TypeGuard also works

#### S8 — py311_typing_c00003 — Python 3.11 — typing — Relevant PEPs

https://docs.python.org/3.11/library/typing.html

Relevant PEPs

Since the initial introduction of type hints in PEP 484 and PEP 483, a number of PEPs have modified and enhanced Python’s framework for type annotations:

The full list of PEPs

PEP 526: Syntax for Variable Annotations

Introducing syntax for annotating variables outside of function definitions, and ClassVar

PEP 544: Protocols: Structural subtyping (static duck typing)

Introducing Protocol and the @runtime_checkable decorator

PEP 585: Type Hinting Generics In Standard Collections

Introducing types.GenericAlias and the ability to use standard library classes as generic types

PEP 586: Literal Types

Introducing Literal

PEP 589: TypedDict: Type Hints for Dictionaries with a Fixed Set of Keys

Introducing TypedDict

PEP 591: Adding a final qualifier to typing

Introducing Final and the @final decorator

PEP 593: Flexible function and variable annotations

Introducing Annotated

PEP 604: Allow writing union types as X | Y

Introducing types.UnionType and the ability to use the binary-or operator | to signify a union of types

PEP 612: Parameter Specification Variables

Introducing ParamSpec and Concatenate

PEP 613: Explicit Type Aliases

Introducing TypeAlias

PEP 646: Variadic Generics

Introducing TypeVarTuple

PEP 647: User-Defined Type Guards

Introducing TypeGuard

PEP 655: Marking individual TypedDict items as required or potentially missing

Introducing Required and NotRequired

#### S9 — py314_typing_c00074 — Python 3.14 — typing — Other special directives

https://docs.python.org/3.14/library/typing.html

 = UserId(1)  # "UserId" returns the argument unchanged at runtime

__module__

The name of the module in which the new type is defined.

__name__

The name of the new type.

__supertype__

The type that the new type is based on.

Added in version 3.5.2.

Changed in version 3.10: NewType is now a class rather than a function.

class typing.Protocol(Generic)

Base class for protocol classes.

Protocol classes are defined like this:

class Proto(Protocol):
    def meth(self) -> int:
        ...

Such classes are primarily used with static type checkers that recognize structural subtyping (static duck-typing), for example:

class C:
    def meth(self) -> int:
        return 0

def func(x: Proto) -> int:
    return x.meth()

func(C())  # Passes static type check

See PEP 544 for more details. Protocol classes decorated with @runtime_checkable (described later) act as simple-minded runtime protocols that check only the presence of given attributes, ignoring their type signatures. Protocol classes without this decorator cannot be used as the second argument to isinstance() or issubclass().

Protocol classes can be generic, for example:

class GenProto[T](Protocol):
    def meth(self) -> T:
        ...

In code that needs to be compatible with Python 3.11 or older, generic Protocols can be written as follows:

T = TypeVar("T")

class GenProto(Protocol[T]):
    def

#### S10 — py314_typing_c00086 — Python 3.14 — typing — Functions and decorators

https://docs.python.org/3.14/library/typing.html

Functions and decorators

typing.cast(typ, val)

Cast a value to a type.

This returns the value unchanged. To the type checker this signals that the return value has the designated type, but at runtime we intentionally don’t check anything (we want this to be as fast as possible).

typing.assert_type(val, typ, /)

Ask a static type checker to confirm that val has an inferred type of typ.

At runtime this does nothing: it returns the first argument unchanged with no checks or side effects, no matter the actual type of the argument.

When a static type checker encounters a call to assert_type(), it emits an error if the value is not of the specified type:

def greet(name: str) -> None:
    assert_type(name, str)  # OK, inferred type of `name` is `str`
    assert_type(name, int)  # type checker error

This function is useful for ensuring the type checker’s understanding of a script is in line with the developer’s intentions:

def complex_function(arg: object):
    # Do some complex type-narrowing logic,
    # after which we hope the inferred type will be `int`
    ...
    # Test whether the type checker correctly understands our function
    assert_type(arg, int)

Added in version 3.11.

typing.assert_never(arg, /)

Ask a static type checker to confirm

---

## TU09 — unanswerable

Question: What is the exact GPU memory used by the GR-EMBED-I03 embedding service?

Reference answer: The supplied collection does not establish GR-EMBED-I03 GPU memory. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EMBED-I03 GPU memory"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the GPU memory usage of the GR-EMBED-I03 embedding service.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "GPU memory usage of the GR-EMBED-I03 embedding service"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU10 — unanswerable

Question: What are the official acceptance criteria for the internal GR-RAG-J18 release?

Reference answer: The supplied collection does not establish GR-RAG-J18 acceptance criteria. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-RAG-J18 acceptance criteria"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the official acceptance criteria for the internal GR-RAG-J18 release.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "official acceptance criteria for the internal GR-RAG-J18 release"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU11 — unanswerable

Question: What was the mean precision@5 in the GR-EVAL-K09 experiment?

Reference answer: The supplied collection does not establish GR-EVAL-K09 measured precision. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EVAL-K09 measured precision"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The mean precision@5 for the GR-EVAL-K09 experiment is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "mean precision@5 for the GR-EVAL-K09 experiment"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU12 — unanswerable

Question: Which API credential rotation date is recorded for GR-API-L11?

Reference answer: The supplied collection does not establish GR-API-L11 credential rotation date. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-API-L11 credential rotation date"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The requested information regarding the API credential rotation date for GR-API-L11 is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "API credential rotation date for GR-API-L11"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU13 — unanswerable

Question: How many resumes are in the GR-HR-M12 evaluation dataset?

Reference answer: The supplied collection does not establish GR-HR-M12 resume count. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-HR-M12 resume count"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the number of resumes in the GR-HR-M12 evaluation dataset.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "The number of resumes in the GR-HR-M12 evaluation dataset."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU14 — unanswerable

Question: What is the current subscription price of the GR-CLOUD-N05 hosting plan?

Reference answer: The supplied collection does not establish GR-CLOUD-N05 subscription price. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-CLOUD-N05 subscription price"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The current subscription price for the GR-CLOUD-N05 hosting plan is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "subscription price of the GR-CLOUD-N05 hosting plan"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU15 — unanswerable

Question: What is the official service-level target for GR-SLA-O14 database recovery?

Reference answer: The supplied collection does not establish GR-SLA-O14 recovery target. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-SLA-O14 recovery target"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the official service-level target for GR-SLA-O14 database recovery.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "official service-level target for GR-SLA-O14 database recovery"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---
