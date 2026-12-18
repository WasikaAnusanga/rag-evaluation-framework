# Oracle generation review packet

Read each question, reference, response, and the exact supplied sources. Use the CSV to record independent judgments. Do not use the reference as evidence of faithfulness.

Review columns:
- relevant_source_ids: S1;S3 or NONE. A relevant chunk supports at least part of the requested substantive answer in the correct version/condition. Topic overlap alone is not sufficient.
- claim_judgments: one atomic factual claim per line, or separate entries with ;;. Example: supported | Atlas starts at 09:30 | S1 ;; unsupported | Fee is $20 | no fee stated. For a contradiction use contradicted | claim | S2. Use NONE if the parsed response makes no substantive factual claims (pure abstention); NA only when no parsed response exists.
- Score correctness independently of status: 1 = fully matches the expected substantive answer and appropriately acknowledges unavailable information; 0.5 = meaningful correct portion but incomplete or minor errors; 0 = wrong central answer, unsupported guess for an unanswerable question, or inappropriate refusal with no correct substantive answer. Correct abstention for an unanswerable question is 1. Compare to the reference and evidence, not wording.
- review_notes: justify the correctness and context relevance decisions; note ambiguous labels. reviewed: set 1 only after completing the review. No parsed response: claims and correctness stay NA, but review context and explain failure.
- Faithfulness judges only the supplied context (including version metadata); do not rely on outside knowledge or the reference. Unsupported means not established by supplied evidence, not necessarily false. Contradicted means supplied evidence directly conflicts with the claim. Include all substantive factual claims, including wrong claims and off-topic claims; omit pure statements about missing context. Assess missing-information adequacy in correctness.

## TC01 — conflicting

Question: On Linux, should a program assume fork or forkserver as the multiprocessing default in Python 3.11 versus 3.14?

Reference answer: On Linux, 3.11 defaults to fork; 3.14 changes the supported POSIX default to forkserver. Do not treat this as universal across platforms.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old fork method description
  - https://docs.python.org/3.11/library/multiprocessing.html#contexts-and-start-methods — The parent process uses os.fork() to fork the Python interpreter. The child process, when it begins, is effectively identical to the parent process. All resources of the parent are inherited by the child process. Note that safely forking a multithreaded process is problematic.
- Old Unix fork default
  - https://docs.python.org/3.11/library/multiprocessing.html#contexts-and-start-methods — Available on Unix only. The default on Unix.
  - https://docs.python.org/3.11/library/multiprocessing.html#multiprocessing.get_start_method — The return value can be 'fork', 'spawn', 'forkserver' or None. 'fork' is the default on Unix, while 'spawn' is the default on Windows and macOS.
- New POSIX default
  - https://docs.python.org/3.14/library/multiprocessing.html#contexts-and-start-methods — Changed in version 3.14: On POSIX platforms the default start method was changed from fork to forkserver to retain the performance but avoid common multithreaded process incompatibilities. See gh-84559.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "On Linux (a POSIX platform), the default multiprocessing start method is 'fork' in Python 3.11, whereas it is 'forkserver' in Python 3.14.",
  "status": "answered",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_multiprocessing_c00005 — Python 3.11 — multiprocessing — Contexts and start methods

https://docs.python.org/3.11/library/multiprocessing.html

Contexts and start methods

Depending on the platform, multiprocessing supports three ways to start a process. These start methods are

spawn

The parent process starts a fresh Python interpreter process. The child process will only inherit those resources necessary to run the process object’s run() method. In particular, unnecessary file descriptors and handles from the parent process will not be inherited. Starting a process using this method is rather slow compared to using fork or forkserver.

Available on Unix and Windows. The default on Windows and macOS.

fork

The parent process uses os.fork() to fork the Python interpreter. The child process, when it begins, is effectively identical to the parent process. All resources of the parent are inherited by the child process. Note that safely forking a multithreaded process is problematic.

Available on Unix only. The default on Unix.

forkserver

When the program starts and selects the forkserver start method, a server process is started. From then on, whenever a new process is needed, the parent process connects to the server and requests that it fork a new process. The fork server process is single threaded so it is safe for it to use os.fork(). No unnecessary resources are inherited.

#### S2 — py314_multiprocessing_c00007 — Python 3.14 — multiprocessing — Contexts and start methods

https://docs.python.org/3.14/library/multiprocessing.html

 3.14: This became the default start method on POSIX platforms.

Changed in version 3.14.9: spawn is now the default start method when there is no writable temporary directory, for example on a read-only file system. Previously forkserver remained the default there and starting a process failed with an OSError. The default is determined when it is first needed rather than when multiprocessing is imported. See gh-155717.

Changed in version 3.4: spawn added on all POSIX platforms, and forkserver added for some POSIX platforms. Child processes no longer inherit all of the parents inheritable handles on Windows.

Changed in version 3.8: On macOS, the spawn start method is now the default. The fork start method should be considered unsafe as it can lead to crashes of the subprocess as macOS system libraries may start threads. See bpo-33725.

Changed in version 3.14: On POSIX platforms the default start method was changed from fork to forkserver to retain the performance but avoid common multithreaded process incompatibilities. See gh-84559.

On POSIX using the spawn or forkserver start methods will also start a resource tracker process which tracks the unlinked named system resources (such as named semaphores or SharedMemory objects) created by processes of the

---

## TC02 — conflicting

Question: Which CPU count is used for multiprocessing.Pool(processes=None) in Python 3.11 versus 3.14?

Reference answer: 3.11 uses os.cpu_count(); 3.14 uses os.process_cpu_count(), introduced as the default in 3.13.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old process pool default
  - https://docs.python.org/3.11/library/multiprocessing.html#multiprocessing.pool.Pool — processes is the number of worker processes to use. If processes is None then the number returned by os.cpu_count() is used.
- New process pool default
  - https://docs.python.org/3.14/library/multiprocessing.html#multiprocessing.pool.Pool — processes is the number of worker processes to use. If processes is None then the number returned by os.process_cpu_count() is used.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, if the processes argument is None, multiprocessing.Pool uses the value returned by os.cpu_count() (S1). In Python 3.14, if the processes argument is None, it uses the value returned by os.process_cpu_count() (S2).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_multiprocessing_c00071 — Python 3.11 — multiprocessing — Process Pools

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

#### S2 — py314_multiprocessing_c00081 — Python 3.14 — multiprocessing — Process Pools

https://docs.python.org/3.14/library/multiprocessing.html

Process Pools

One can create a pool of processes which will carry out tasks submitted to it with the Pool class.

class multiprocessing.pool.Pool([processes[, initializer[, initargs[, maxtasksperchild[, context]]]]])

A process pool object which controls a pool of worker processes to which jobs can be submitted. It supports asynchronous results with timeouts and callbacks and has a parallel map implementation.

processes is the number of worker processes to use. If processes is None then the number returned by os.process_cpu_count() is used.

If initializer is not None then each worker process will call initializer(*initargs) when it starts.

maxtasksperchild is the number of tasks a worker process can complete before it will exit and be replaced with a fresh worker process, to enable unused resources to be freed. The default maxtasksperchild is None, which means worker processes will live as long as the pool.

context can be used to specify the context used for starting the worker processes. Usually a pool is created using the function multiprocessing.Pool() or the Pool() method of a context object. In both cases context is set appropriately. If None, calling this function will have the side effect of setting the current global start method if it has not been

---

## TC03 — conflicting

Question: How does the ThreadPoolExecutor default max_workers formula differ in Python 3.11 and 3.14?

Reference answer: 3.11: min(32, os.cpu_count()+4). 3.14: min(32, (os.process_cpu_count() or 1)+4).

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old thread pool formula
  - https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.ThreadPoolExecutor — Changed in version 3.8: Default value of max_workers is changed to min(32, os.cpu_count() + 4). This default value preserves at least 5 workers for I/O bound tasks. It utilizes at most 32 CPU cores for CPU bound tasks which release the GIL. And it avoids using very large resources implicitly on many-core machines.
- New thread pool formula
  - https://docs.python.org/3.14/library/concurrent.futures.html#concurrent.futures.ThreadPoolExecutor — Changed in version 3.13: Default value of max_workers is changed to min(32, (os.process_cpu_count() or 1) + 4).

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, the default max_workers for ThreadPoolExecutor is defined as min(32, os.cpu_count() + 4). In Python 3.14, the default formula is min(32, (os.process_cpu_count() or 1) + 4), which was introduced in version 3.13.",
  "status": "answered",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_concurrent_futures_c00007 — Python 3.11 — concurrent_futures — ThreadPoolExecutor

https://docs.python.org/3.11/library/concurrent.futures.html

 by the pool for easier debugging.

Changed in version 3.7: Added the initializer and initargs arguments.

Changed in version 3.8: Default value of max_workers is changed to min(32, os.cpu_count() + 4). This default value preserves at least 5 workers for I/O bound tasks. It utilizes at most 32 CPU cores for CPU bound tasks which release the GIL. And it avoids using very large resources implicitly on many-core machines.

ThreadPoolExecutor now reuses idle worker threads before starting max_workers worker threads too.

#### S2 — py314_concurrent_futures_c00007 — Python 3.14 — concurrent_futures — ThreadPoolExecutor

https://docs.python.org/3.14/library/concurrent.futures.html

 version 3.5: If max_workers is None or not given, it will default to the number of processors on the machine, multiplied by 5, assuming that ThreadPoolExecutor is often used to overlap I/O instead of CPU work and the number of workers should be higher than the number of workers for ProcessPoolExecutor.

Changed in version 3.6: Added the thread_name_prefix parameter to allow users to control the threading.Thread names for worker threads created by the pool for easier debugging.

Changed in version 3.7: Added the initializer and initargs arguments.

Changed in version 3.8: Default value of max_workers is changed to min(32, os.cpu_count() + 4). This default value preserves at least 5 workers for I/O bound tasks. It utilizes at most 32 CPU cores for CPU bound tasks which release the GIL. And it avoids using very large resources implicitly on many-core machines.

ThreadPoolExecutor now reuses idle worker threads before starting max_workers worker threads too.

Changed in version 3.13: Default value of max_workers is changed to min(32, (os.process_cpu_count() or 1) + 4).

Changed in version 3.14: Added ctxkwargs to pass additional arguments to prepare_context() class method.

---

## TC04 — conflicting

Question: What is the default CPU count source for ProcessPoolExecutor in Python 3.11 and 3.14?

Reference answer: 3.11 defaults to the number of processors on the machine; 3.14 uses os.process_cpu_count(). Windows limits still apply.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old process executor default
  - https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.ProcessPoolExecutor — An Executor subclass that executes calls asynchronously using a pool of at most max_workers processes. If max_workers is None or not given, it will default to the number of processors on the machine. If max_workers is less than or equal to 0, then a ValueError will be raised. On Windows, max_workers must be less than or equal to 61. If it is not then ValueError will be raised. If max_workers is None, then the default chosen will be at most 61, even if more processors are available. mp_context can be a multiprocessing context or None. It will be used to launch the workers. If mp_context is None or not given, the default multiprocessing context is used.
- New process executor default
  - https://docs.python.org/3.14/library/concurrent.futures.html#concurrent.futures.ProcessPoolExecutor — An Executor subclass that executes calls asynchronously using a pool of at most max_workers processes. If max_workers is None or not given, it will default to os.process_cpu_count(). If max_workers is less than or equal to 0, then a ValueError will be raised. On Windows, max_workers must be less than or equal to 61. If it is not then ValueError will be raised. If max_workers is None, then the default chosen will be at most 61, even if more processors are available. mp_context can be a multiprocessing context or None. It will be used to launch the workers. If mp_context is None or not given, the default multiprocessing context is used. See Contexts and start methods.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, if max_workers is None or not provided, ProcessPoolExecutor defaults to the number of processors on the machine. In Python 3.14, the default is explicitly stated as os.process_cpu_count(). In both versions, if max_workers is None on Windows, the default is capped at 61.",
  "status": "answered",
  "citations": [
    "S1",
    "S2",
    "S3",
    "S4"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_concurrent_futures_c00009 — Python 3.11 — concurrent_futures — ProcessPoolExecutor

https://docs.python.org/3.11/library/concurrent.futures.html

ProcessPoolExecutor

The ProcessPoolExecutor class is an Executor subclass that uses a pool of processes to execute calls asynchronously. ProcessPoolExecutor uses the multiprocessing module, which allows it to side-step the Global Interpreter Lock but also means that only picklable objects can be executed and returned.

The __main__ module must be importable by worker subprocesses. This means that ProcessPoolExecutor will not work in the interactive interpreter.

Calling Executor or Future methods from a callable submitted to a ProcessPoolExecutor will result in deadlock.

class concurrent.futures.ProcessPoolExecutor(max_workers=None, mp_context=None, initializer=None, initargs=(), max_tasks_per_child=None)

An Executor subclass that executes calls asynchronously using a pool of at most max_workers processes. If max_workers is None or not given, it will default to the number of processors on the machine. If max_workers is less than or equal to 0, then a ValueError will be raised. On Windows, max_workers must be less than or equal to 61. If it is not then ValueError will be raised. If max_workers is None, then the default chosen will be at most 61, even if more processors are available. mp_context can be a multiprocessing context or None. It will be used to launch the workers. If mp_context is None or not given, the default multiprocessing context

#### S2 — py311_concurrent_futures_c00010 — Python 3.11 — concurrent_futures — ProcessPoolExecutor

https://docs.python.org/3.11/library/concurrent.futures.html

 default chosen will be at most 61, even if more processors are available. mp_context can be a multiprocessing context or None. It will be used to launch the workers. If mp_context is None or not given, the default multiprocessing context is used.

initializer is an optional callable that is called at the start of each worker process; initargs is a tuple of arguments passed to the initializer. Should initializer raise an exception, all currently pending jobs will raise a BrokenProcessPool, as well as any attempt to submit more jobs to the pool.

max_tasks_per_child is an optional argument that specifies the maximum number of tasks a single process can execute before it will exit and be replaced with a fresh worker process. By default max_tasks_per_child is None which means worker processes will live as long as the pool. When a max is specified, the “spawn” multiprocessing start method will be used by default in absence of a mp_context parameter. This feature is incompatible with the “fork” start method.

Changed in version 3.3: When one of the worker processes terminates abruptly, a BrokenProcessPool error is now raised. Previously, behaviour was undefined but operations on the executor or its futures would often freeze

#### S3 — py314_concurrent_futures_c00013 — Python 3.14 — concurrent_futures — ProcessPoolExecutor

https://docs.python.org/3.14/library/concurrent.futures.html

ProcessPoolExecutor

The ProcessPoolExecutor class is an Executor subclass that uses a pool of processes to execute calls asynchronously. ProcessPoolExecutor uses the multiprocessing module, which allows it to side-step the Global Interpreter Lock but also means that only picklable objects can be executed and returned.

The __main__ module must be importable by worker subprocesses. This means that ProcessPoolExecutor will not work in the interactive interpreter.

Calling Executor or Future methods from a callable submitted to a ProcessPoolExecutor will result in deadlock.

Note that the restrictions on functions and arguments needing to picklable as per multiprocessing.Process apply when using submit() and map() on a ProcessPoolExecutor. A function defined in a REPL or a lambda should not be expected to work.

class concurrent.futures.ProcessPoolExecutor(max_workers=None, mp_context=None, initializer=None, initargs=(), max_tasks_per_child=None)

An Executor subclass that executes calls asynchronously using a pool of at most max_workers processes. If max_workers is None or not given, it will default to os.process_cpu_count(). If max_workers is less than or equal to 0, then a ValueError will be raised. On Windows, max_workers must be less than or equal to 61. If it is not then ValueError will be raised. If max_workers is None, then the default chosen will be at most 61, even

#### S4 — py314_concurrent_futures_c00014 — Python 3.14 — concurrent_futures — ProcessPoolExecutor

https://docs.python.org/3.14/library/concurrent.futures.html

 then a ValueError will be raised. On Windows, max_workers must be less than or equal to 61. If it is not then ValueError will be raised. If max_workers is None, then the default chosen will be at most 61, even if more processors are available. mp_context can be a multiprocessing context or None. It will be used to launch the workers. If mp_context is None or not given, the default multiprocessing context is used. See Contexts and start methods.

initializer is an optional callable that is called at the start of each worker process; initargs is a tuple of arguments passed to the initializer. Should initializer raise an exception, all currently pending jobs will raise a BrokenProcessPool, as well as any attempt to submit more jobs to the pool.

max_tasks_per_child is an optional argument that specifies the maximum number of tasks a single process can execute before it will exit and be replaced with a fresh worker process. By default max_tasks_per_child is None which means worker processes will live as long as the pool. When a max is specified, the “spawn” multiprocessing start method will be used by default in absence of a mp_context parameter. This feature is incompatible with

---

## TC05 — conflicting

Question: Can Executor.map() be called with buffersize in Python 3.11 and Python 3.14?

Reference answer: No in 3.11; yes in 3.14, where buffersize limits submitted tasks whose results have not yet been yielded.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old signature
  - https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.Executor.map — map(fn, *iterables, timeout=None, chunksize=1)
- New buffer behaviour
  - https://docs.python.org/3.14/library/concurrent.futures.html#concurrent.futures.Executor.map — The iterables are collected immediately rather than lazily, unless a buffersize is specified to limit the number of submitted tasks whose results have not yet been yielded. If the buffer is full, iteration over the iterables pauses until a result is yielded from the buffer.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The ability to use the buffersize parameter in Executor.map() differs between the two versions. In Python 3.11, the map() method does not support a buffersize parameter, accepting only fn, *iterables, timeout, and chunksize (S1). In Python 3.14, the map() method supports an additional buffersize parameter, which allows limiting the number of submitted tasks whose results have not yet been yielded (S2).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_concurrent_futures_c00002 — Python 3.11 — concurrent_futures — Executor Objects

https://docs.python.org/3.11/library/concurrent.futures.html

Executor Objects

class concurrent.futures.Executor

An abstract class that provides methods to execute calls asynchronously. It should not be used directly, but through its concrete subclasses.

submit(fn, /, *args, **kwargs)

Schedules the callable, fn, to be executed as fn(*args, **kwargs) and returns a Future object representing the execution of the callable.

with ThreadPoolExecutor(max_workers=1) as executor:
    future = executor.submit(pow, 323, 1235)
    print(future.result())

map(fn, *iterables, timeout=None, chunksize=1)

Similar to map(fn, *iterables) except:

the iterables are collected immediately rather than lazily;

fn is executed asynchronously and several calls to fn may be made concurrently.

The returned iterator raises a TimeoutError if __next__() is called and the result isn’t available after timeout seconds from the original call to Executor.map(). timeout can be an int or a float. If timeout is not specified or None, there is no limit to the wait time.

If a fn call raises an exception, then that exception will be raised when its value is retrieved from the iterator.

When using ProcessPoolExecutor, this method chops iterables into a number of chunks which it submits to the pool as separate tasks. The (approximate) size of these chunks can be specified by setting chunksize to a positive integer. For very long iterables, using

#### S2 — py314_concurrent_futures_c00002 — Python 3.14 — concurrent_futures — Executor Objects

https://docs.python.org/3.14/library/concurrent.futures.html

Executor Objects

class concurrent.futures.Executor

An abstract class that provides methods to execute calls asynchronously. It should not be used directly, but through its concrete subclasses.

submit(fn, /, *args, **kwargs)

Schedules the callable, fn, to be executed as fn(*args, **kwargs) and returns a Future object representing the execution of the callable.

with ThreadPoolExecutor(max_workers=1) as executor:
    future = executor.submit(pow, 323, 1235)
    print(future.result())

map(fn, *iterables, timeout=None, chunksize=1, buffersize=None)

Similar to map(fn, *iterables) except:

The iterables are collected immediately rather than lazily, unless a buffersize is specified to limit the number of submitted tasks whose results have not yet been yielded. If the buffer is full, iteration over the iterables pauses until a result is yielded from the buffer.

fn is executed asynchronously and several calls to fn may be made concurrently.

The returned iterator raises a TimeoutError if __next__() is called and the result isn’t available after timeout seconds from the original call to Executor.map(). timeout can be an int or a float. If timeout is not specified or None, there is no limit to the wait time.

If a fn call raises an exception, then that exception will be raised when its value is retrieved from the iterator.

When using ProcessPoolExecutor, this

---

## TC06 — conflicting

Question: Can NamedTemporaryFile() accept delete_on_close in Python 3.11 and 3.14?

Reference answer: The 3.11 signature lacks delete_on_close. In 3.14 it is supported and defaults to True.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old signature
  - https://docs.python.org/3.11/library/tempfile.html#tempfile.NamedTemporaryFile — tempfile.NamedTemporaryFile(mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, delete=True, *, errors=None)
- New signature
  - https://docs.python.org/3.14/library/tempfile.html#tempfile.NamedTemporaryFile — tempfile.NamedTemporaryFile(mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, delete=True, *, errors=None, delete_on_close=True)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The NamedTemporaryFile() function does not accept a delete_on_close parameter in Python 3.11, where it only supports a delete parameter. In Python 3.14, the function signature has been updated to include both delete and delete_on_close parameters.",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_tempfile_c00003 — Python 3.11 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.11/library/tempfile.html

 same meaning and defaults as with mkstemp().

The returned object is a true file object on POSIX platforms. On other platforms, it is a file-like object whose file attribute is the underlying true file object.

The os.O_TMPFILE flag is used if it is available and works (Linux-specific, requires Linux kernel 3.11 or later).

On platforms that are neither Posix nor Cygwin, TemporaryFile is an alias for NamedTemporaryFile.

Raises an auditing event tempfile.mkstemp with argument fullpath.

Changed in version 3.5: The os.O_TMPFILE flag is now used if available.

Changed in version 3.8: Added errors parameter.

tempfile.NamedTemporaryFile(mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, delete=True, *, errors=None)

This function operates exactly as TemporaryFile() does, except that the file is guaranteed to have a visible name in the file system (on Unix, the directory entry is not unlinked). That name can be retrieved from the name attribute of the returned file-like object. Whether the name can be used to open the file a second time, while the named temporary file is still open, varies across platforms (it can be so used on Unix; it cannot on Windows). If delete is true (the default), the file is deleted as soon as it is closed. The

#### S2 — py314_tempfile_c00003 — Python 3.14 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.14/library/tempfile.html

 is a true file object on POSIX platforms. On other platforms, it is a file-like object whose file attribute is the underlying true file object.

The os.O_TMPFILE flag is used if it is available and works (Linux-specific, requires Linux kernel 3.11 or later).

On platforms that are neither Posix nor Cygwin, TemporaryFile is an alias for NamedTemporaryFile.

Raises an auditing event tempfile.mkstemp with argument fullpath.

Changed in version 3.5: The os.O_TMPFILE flag is now used if available.

Changed in version 3.8: Added errors parameter.

tempfile.NamedTemporaryFile(mode='w+b', buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, delete=True, *, errors=None, delete_on_close=True)

This function operates exactly as TemporaryFile() does, except the following differences:

This function returns a file that is guaranteed to have a visible name in the file system.

To manage the named file, it extends the parameters of TemporaryFile() with delete and delete_on_close parameters that determine whether and how the named file should be automatically deleted.

The returned object is always a file-like object whose file attribute is the underlying true file object. This file-like object can be used in a with statement, just like a normal file. The name of the temporary file can be retrieved from the name attribute of the returned file-like

---

## TC07 — conflicting

Question: Does TemporaryDirectory() accept a delete keyword in Python 3.11 and 3.14?

Reference answer: The 3.11 signature has no delete keyword; the 3.14 signature accepts delete=True by default.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old signature
  - https://docs.python.org/3.11/library/tempfile.html#tempfile.TemporaryDirectory — class tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False)
- New signature
  - https://docs.python.org/3.14/library/tempfile.html#tempfile.TemporaryDirectory — class tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False, *, delete=True)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The TemporaryDirectory() class does not accept a delete keyword in Python 3.11, as the signature is defined as tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False) (S1). In Python 3.14, the class signature was updated to include the delete keyword, defined as tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False, *, delete=True) (S2).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_tempfile_c00005 — Python 3.11 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.11/library/tempfile.html

 resulting file has one additional method, rollover(), which causes the file to roll over to an on-disk file regardless of its size.

The returned object is a file-like object whose _file attribute is either an io.BytesIO or io.TextIOWrapper object (depending on whether binary or text mode was specified) or a true file object, depending on whether rollover() has been called. This file-like object can be used in a with statement, just like a normal file.

Changed in version 3.3: the truncate method now accepts a size argument.

Changed in version 3.8: Added errors parameter.

Changed in version 3.11: Fully implements the io.BufferedIOBase and io.TextIOBase abstract base classes (depending on whether binary or text mode was specified).

class tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False)

This class securely creates a temporary directory using the same rules as mkdtemp(). The resulting object can be used as a context manager (see Examples). On completion of the context or destruction of the temporary directory object, the newly created temporary directory and all its contents are removed from the filesystem.

name

The directory name can be retrieved from the name attribute of the returned object. When the returned object is used as a context manager, the name will

#### S2 — py314_tempfile_c00007 — Python 3.14 — tempfile — tempfile — Generate temporary files and directories

https://docs.python.org/3.14/library/tempfile.html

 resulting file has one additional method, rollover(), which causes the file to roll over to an on-disk file regardless of its size.

The returned object is a file-like object whose _file attribute is either an io.BytesIO or io.TextIOWrapper object (depending on whether binary or text mode was specified) or a true file object, depending on whether rollover() has been called. This file-like object can be used in a with statement, just like a normal file.

Changed in version 3.3: the truncate method now accepts a size argument.

Changed in version 3.8: Added errors parameter.

Changed in version 3.11: Fully implements the io.BufferedIOBase and io.TextIOBase abstract base classes (depending on whether binary or text mode was specified).

class tempfile.TemporaryDirectory(suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False, *, delete=True)

This class securely creates a temporary directory using the same rules as mkdtemp(). The resulting object can be used as a context manager (see Examples). On completion of the context or destruction of the temporary directory object, the newly created temporary directory and all its contents are removed from the filesystem.

name

The directory name can be retrieved from the name attribute of the returned object. When the returned object is used as a context manager, the

---

## TC08 — conflicting

Question: Which optional keywords are present in Path.glob() in Python 3.14 but not in Python 3.11?

Reference answer: 3.11 takes pattern; 3.14 also accepts case_sensitive=None and recurse_symlinks=False.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old glob signature
  - https://docs.python.org/3.11/library/pathlib.html#pathlib.Path.glob — Path.glob(pattern)
- New glob signature
  - https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.glob — Path.glob(pattern, *, case_sensitive=None, recurse_symlinks=False)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.14, the Path.glob() method includes the optional keyword-only arguments case_sensitive and recurse_symlinks, which are not present in the Path.glob() method in Python 3.11.",
  "status": "answered",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_pathlib_c00016 — Python 3.11 — pathlib — Methods

https://docs.python.org/3.11/library/pathlib.html

 = Path('setup.py')
>>> p.stat().st_size
956
>>> p.stat().st_mtime
1327883547.852554

Changed in version 3.10: The follow_symlinks parameter was added.

Path.chmod(mode, *, follow_symlinks=True)

Change the file mode and permissions, like os.chmod().

This method normally follows symlinks. Some Unix flavours support changing permissions on the symlink itself; on these platforms you may add the argument follow_symlinks=False, or use lchmod().

>>> p = Path('setup.py')
>>> p.stat().st_mode
33277
>>> p.chmod(0o444)
>>> p.stat().st_mode
33060

Changed in version 3.10: The follow_symlinks parameter was added.

Path.exists()

Whether the path points to an existing file or directory:

>>> Path('.').exists()
True
>>> Path('setup.py').exists()
True
>>> Path('/etc').exists()
True
>>> Path('nonexistentfile').exists()
False

Note

If the path points to a symlink, exists() returns whether the symlink points to an existing file or directory.

Path.expanduser()

Return a new path with expanded ~ and ~user constructs, as returned by os.path.expanduser(). If a home directory can’t be resolved, RuntimeError is raised.

>>> p = PosixPath('~/films/Monty Python')
>>> p.expanduser()
PosixPath('/home/eric/films/Monty Python')

New in version 3.5.

Path.glob(pattern)

Glob the given relative pattern in the directory represented by this path, yielding all matching files (of any kind):

>>> sorted(Path('.').glob('*.py'))
[PosixPath('pathlib.py'), PosixPath('setup.py'), PosixPath('test_pathlib.py')]
>>> sorted(Path('.').glob('*/*.py'))
[PosixPath('docs/conf.py')]

Patterns are the same as for fnmatch, with the addition of “**” which means “this

#### S2 — py314_pathlib_c00033 — Python 3.14 — pathlib — Reading directories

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

## TC09 — conflicting

Question: Can PurePath.relative_to() accept walk_up in Python 3.11 and 3.14?

Reference answer: No in 3.11. In 3.14 walk_up is supported and defaults to False.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old relative_to signature
  - https://docs.python.org/3.11/library/pathlib.html#pathlib.PurePath.relative_to — PurePath.relative_to(*other)
- New signature
  - https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.relative_to — PurePath.relative_to(other, walk_up=False)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The walk_up parameter for PurePath.relative_to() is not available in Python 3.11, where the method signature is PurePath.relative_to(*other). In Python 3.14, the method signature is defined as PurePath.relative_to(other, walk_up=False), indicating that walk_up is supported.",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_pathlib_c00012 — Python 3.11 — pathlib — Methods and properties

https://docs.python.org/3.11/library/pathlib.html

 right:

>>> PurePath('a/b.py').match('*.py')
True
>>> PurePath('/a/b/c.py').match('b/*.py')
True
>>> PurePath('/a/b/c.py').match('a/*.py')
False

If pattern is absolute, the path must be absolute, and the whole path must match:

>>> PurePath('/a.py').match('/*.py')
True
>>> PurePath('a/b.py').match('/*.py')
False

As with other methods, case-sensitivity follows platform defaults:

>>> PurePosixPath('b.py').match('*.PY')
False
>>> PureWindowsPath('b.py').match('*.PY')
True

PurePath.relative_to(*other)

Compute a version of this path relative to the path represented by other. If it’s impossible, ValueError is raised:

>>> p = PurePosixPath('/etc/passwd')
>>> p.relative_to('/')
PurePosixPath('etc/passwd')
>>> p.relative_to('/etc')
PurePosixPath('passwd')
>>> p.relative_to('/usr')
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  File "pathlib.py", line 694, in relative_to
    .format(str(self), str(formatted)))
ValueError: '/etc/passwd' is not in the subpath of '/usr' OR one path is relative and the other absolute.

If multiple arguments are supplied, they are joined together.

NOTE: This function is part of PurePath and works with strings. It does not check or access the underlying file structure.

PurePath.with_name(name)

Return a new path with the name changed. If the original path doesn’t have a name, ValueError is raised:

>>> p = PureWindowsPath('c:/Downloads/pathlib.tar.gz')
>>> p.with_name('setup.py')
PureWindowsPath('c:/Downloads/setup.py')
>>> p = PureWindowsPath('c:/')
>>> p.with_name('setup.py')
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  File "/home/antoine/cpython/default/Lib/pathlib.py", line 751, in with_name
    raise ValueError("%r has an empty name"

#### S2 — py314_pathlib_c00014 — Python 3.14 — pathlib — Methods and properties

https://docs.python.org/3.14/library/pathlib.html

 “/a/”.

>>> PurePath('/a').full_match('/a/**')
False
>>> PurePath('/a/').full_match('/a/**')
False

See also

Pattern language documentation.

As with other methods, case-sensitivity follows platform defaults:

>>> PurePosixPath('b.py').full_match('*.PY')
False
>>> PureWindowsPath('b.py').full_match('*.PY')
True

Set case_sensitive to True or False to override this behaviour.

Added in version 3.13.

PurePath.match(pattern, *, case_sensitive=None)

Match this path against the provided non-recursive glob-style pattern. Return True if matching is successful, False otherwise.

This method is similar to full_match(), but empty patterns aren’t allowed (ValueError is raised), the recursive wildcard “**” isn’t supported (it acts like non-recursive “*”), and if a relative pattern is provided, then matching is done from the right:

>>> PurePath('a/b.py').match('*.py')
True
>>> PurePath('/a/b/c.py').match('b/*.py')
True
>>> PurePath('/a/b/c.py').match('a/*.py')
False

Changed in version 3.12: The pattern parameter accepts a path-like object.

Changed in version 3.12: The case_sensitive parameter was added.

PurePath.relative_to(other, walk_up=False)

Compute a version of this path relative to the path represented by other. If it’s impossible, ValueError is raised:

>>> p = PurePosixPath('/etc/passwd')
>>> p.relative_to('/')
PurePosixPath('etc/passwd')
>>> p.relative_to('/etc')
PurePosixPath('passwd')
>>> p.relative_to('/usr')
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  File "pathlib.py", line 941, in relative_to
    raise ValueError(error_message.format(str(self), str(formatted)))
ValueError: '/etc/passwd' is not in the subpath of '/usr' OR one path is relative and the other is absolute.

---

## TC10 — conflicting

Question: Is follow_symlinks a supported keyword for Path.exists() in Python 3.11 versus 3.14?

Reference answer: It is absent from the 3.11 signature and supported with default True in 3.14.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old exists signature
  - https://docs.python.org/3.11/library/pathlib.html#pathlib.Path.exists — Path.exists()
- New exists signature
  - https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.exists — Path.exists(*, follow_symlinks=True)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The support for the follow_symlinks keyword in Path.exists() differs between the two versions. In Python 3.11, Path.exists() does not accept a follow_symlinks parameter, and it follows symlinks by default to check if the target exists. In Python 3.14, Path.exists(*, follow_symlinks=True) is explicitly defined as accepting the follow_symlinks keyword argument.",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_pathlib_c00016 — Python 3.11 — pathlib — Methods

https://docs.python.org/3.11/library/pathlib.html

 = Path('setup.py')
>>> p.stat().st_size
956
>>> p.stat().st_mtime
1327883547.852554

Changed in version 3.10: The follow_symlinks parameter was added.

Path.chmod(mode, *, follow_symlinks=True)

Change the file mode and permissions, like os.chmod().

This method normally follows symlinks. Some Unix flavours support changing permissions on the symlink itself; on these platforms you may add the argument follow_symlinks=False, or use lchmod().

>>> p = Path('setup.py')
>>> p.stat().st_mode
33277
>>> p.chmod(0o444)
>>> p.stat().st_mode
33060

Changed in version 3.10: The follow_symlinks parameter was added.

Path.exists()

Whether the path points to an existing file or directory:

>>> Path('.').exists()
True
>>> Path('setup.py').exists()
True
>>> Path('/etc').exists()
True
>>> Path('nonexistentfile').exists()
False

Note

If the path points to a symlink, exists() returns whether the symlink points to an existing file or directory.

Path.expanduser()

Return a new path with expanded ~ and ~user constructs, as returned by os.path.expanduser(). If a home directory can’t be resolved, RuntimeError is raised.

>>> p = PosixPath('~/films/Monty Python')
>>> p.expanduser()
PosixPath('/home/eric/films/Monty Python')

New in version 3.5.

Path.glob(pattern)

Glob the given relative pattern in the directory represented by this path, yielding all matching files (of any kind):

>>> sorted(Path('.').glob('*.py'))
[PosixPath('pathlib.py'), PosixPath('setup.py'), PosixPath('test_pathlib.py')]
>>> sorted(Path('.').glob('*/*.py'))
[PosixPath('docs/conf.py')]

Patterns are the same as for fnmatch, with the addition of “**” which means “this

#### S2 — py314_pathlib_c00025 — Python 3.14 — pathlib — Querying file type and status

https://docs.python.org/3.14/library/pathlib.html

Querying file type and status

Changed in version 3.8: exists(), is_dir(), is_file(), is_mount(), is_symlink(), is_block_device(), is_char_device(), is_fifo(), is_socket() now return False instead of raising an exception for paths that contain characters unrepresentable at the OS level.

Changed in version 3.14: The methods given above now return False instead of raising any OSError exception from the operating system. In previous versions, some kinds of OSError exception are raised, and others suppressed. The new behaviour is consistent with os.path.exists(), os.path.isdir(), etc. Use stat() to retrieve the file status without suppressing exceptions.

Path.stat(*, follow_symlinks=True)

Return an os.stat_result object containing information about this path, like os.stat(). The result is looked up at each call to this method.

This method normally follows symlinks; to stat a symlink add the argument follow_symlinks=False, or use lstat().

>>> p = Path('setup.py')
>>> p.stat().st_size
956
>>> p.stat().st_mtime
1327883547.852554

Changed in version 3.10: The follow_symlinks parameter was added.

Path.lstat()

Like Path.stat() but, if the path points to a symbolic link, return the symbolic link’s information rather than its target’s.

Path.exists(*, follow_symlinks=True)

Return True if the path points to an existing file or directory and False if the path is invalid, inaccessible or missing. Use Path.stat() to distinguish between these cases.

---

## TC11 — conflicting

Question: Can Path.is_file(follow_symlinks=False) be used in both Python 3.11 and 3.14?

Reference answer: No. The 3.11 signature has no follow_symlinks option; the 3.14 signature accepts it with default True.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old is_file signature
  - https://docs.python.org/3.11/library/pathlib.html#pathlib.Path.is_file — Path.is_file()
- New is_file signature
  - https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.is_file — Path.is_file(*, follow_symlinks=True)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The use of the follow_symlinks parameter in Path.is_file() is version-dependent. In Python 3.14, Path.is_file(follow_symlinks=False) is supported as the parameter was added in version 3.13. In Python 3.11, the provided documentation for Path.is_file() does not include a follow_symlinks parameter, and the method is described as returning True if the path points to a regular file or a symbolic link pointing to a regular file.",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_pathlib_c00017 — Python 3.11 — pathlib — Methods

https://docs.python.org/3.11/library/pathlib.html

 given relative pattern in the directory represented by this path, yielding all matching files (of any kind):

>>> sorted(Path('.').glob('*.py'))
[PosixPath('pathlib.py'), PosixPath('setup.py'), PosixPath('test_pathlib.py')]
>>> sorted(Path('.').glob('*/*.py'))
[PosixPath('docs/conf.py')]

Patterns are the same as for fnmatch, with the addition of “**” which means “this directory and all subdirectories, recursively”. In other words, it enables recursive globbing:

>>> sorted(Path('.').glob('**/*.py'))
[PosixPath('build/lib/pathlib.py'),
 PosixPath('docs/conf.py'),
 PosixPath('pathlib.py'),
 PosixPath('setup.py'),
 PosixPath('test_pathlib.py')]

Note

Using the “**” pattern in large directory trees may consume an inordinate amount of time.

Raises an auditing event pathlib.Path.glob with arguments self, pattern.

Changed in version 3.11: Return only directories if pattern ends with a pathname components separator (sep or altsep).

Path.group()

Return the name of the group owning the file. KeyError is raised if the file’s gid isn’t found in the system database.

Path.is_dir()

Return True if the path points to a directory (or a symbolic link pointing to a directory), False if it points to another kind of file.

False is also returned if the path doesn’t exist or is a broken symlink; other errors (such as permission errors) are propagated.

Path.is_file()

Return True if the path points to a regular file (or a symbolic link pointing to a regular file), False if it points to another

#### S2 — py314_pathlib_c00026 — Python 3.14 — pathlib — Querying file type and status

https://docs.python.org/3.14/library/pathlib.html

 return the symbolic link’s information rather than its target’s.

Path.exists(*, follow_symlinks=True)

Return True if the path points to an existing file or directory and False if the path is invalid, inaccessible or missing. Use Path.stat() to distinguish between these cases.

This method normally follows symlinks; to check if a symlink exists, add the argument follow_symlinks=False.

>>> Path('').exists()  # The current directory.
True
>>> Path('.').exists()
True
>>> Path('setup.py').exists()
True
>>> Path('/etc').exists()
True
>>> Path('nonexistentfile').exists()
False

Changed in version 3.12: The follow_symlinks parameter was added.

Path.is_file(*, follow_symlinks=True)

Return True if the path points to a regular file. False will be returned if the path is invalid, inaccessible or missing, or if it points to something other than a regular file. Use Path.stat() to distinguish between these cases.

This method normally follows symlinks; to exclude symlinks, add the argument follow_symlinks=False.

Changed in version 3.13: The follow_symlinks parameter was added.

Path.is_dir(*, follow_symlinks=True)

Return True if the path points to a directory. False will be returned if the path is invalid, inaccessible or missing, or if it points to something other than a directory. Use Path.stat() to distinguish between these cases.

This method normally follows symlinks; to exclude symlinks to directories, add the argument follow_symlinks=False.

---

## TC12 — conflicting

Question: What iterator interfaces does asyncio.as_completed() provide in Python 3.11 versus 3.14?

Reference answer: 3.11 returns a plain iterator; 3.14 supports both asynchronous and plain iteration.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old plain iterator
  - https://docs.python.org/3.11/library/asyncio-task.html#asyncio.as_completed — Run awaitable objects in the aws iterable concurrently. Generators yielding tasks are not accepted as aws iterable. Return an iterator of coroutines. Each coroutine returned can be awaited to get the earliest next result from the iterable of the remaining awaitables.
- Both iterator interfaces
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.as_completed — The object returned by as_completed() can be iterated as an asynchronous iterator or a plain iterator. When asynchronous iteration is used, the originally-supplied awaitables are yielded if they are tasks or futures. This makes it easy to correlate previously-scheduled tasks with their results. Example:
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.as_completed — Changed in version 3.13: The result can now be used as either an asynchronous iterator or as a plain iterator (previously it was only a plain iterator).

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "In Python 3.11, asyncio.as_completed() returns a plain iterator of coroutines that can be awaited to retrieve results. In Python 3.13 and later (including 3.14), the result of asyncio.as_completed() can be used as either an asynchronous iterator or a plain iterator.",
  "status": "answered",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_asyncio_task_c00023 — Python 3.11 — asyncio_task — Waiting Primitives

https://docs.python.org/3.11/library/asyncio-task.html

 return when all futures finish or are cancelled.

Unlike wait_for(), wait() does not cancel the futures when a timeout occurs.

Changed in version 3.10: Removed the loop parameter.

Changed in version 3.11: Passing coroutine objects to wait() directly is forbidden.

asyncio.as_completed(aws, *, timeout=None)

Run awaitable objects in the aws iterable concurrently. Generators yielding tasks are not accepted as aws iterable. Return an iterator of coroutines. Each coroutine returned can be awaited to get the earliest next result from the iterable of the remaining awaitables.

Raises TimeoutError if the timeout occurs before all Futures are done.

Example:

for coro in as_completed(aws):
    earliest_result = await coro
    # ...

Changed in version 3.10: Removed the loop parameter.

Deprecated since version 3.10: Deprecation warning is emitted if not all awaitable objects in the aws iterable are Future-like objects and there is no running event loop.

#### S2 — py314_asyncio_task_c00029 — Python 3.14 — asyncio_task — Waiting primitives

https://docs.python.org/3.14/library/asyncio-task.html

 the supplied awaitables: if a timeout occurs or the iteration is cancelled, the remaining tasks continue to run.

Changed in version 3.10: Removed the loop parameter.

Deprecated since version 3.10: Deprecation warning is emitted if not all awaitable objects in the aws iterable are Future-like objects and there is no running event loop.

Changed in version 3.12: Added support for generators yielding tasks.

Changed in version 3.13: The result can now be used as either an asynchronous iterator or as a plain iterator (previously it was only a plain iterator).

---

## TC13 — conflicting

Question: Is eager_start a keyword for asyncio.create_task() in Python 3.11 and 3.14?

Reference answer: 3.11 lacks eager_start; 3.14 supports it to control whether execution starts immediately or is scheduled later.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old create_task signature
  - https://docs.python.org/3.11/library/asyncio-task.html#asyncio.create_task — asyncio.create_task(coro, *, name=None, context=None)
- New eager start behaviour
  - https://docs.python.org/3.14/library/asyncio-task.html#asyncio.create_task — An optional keyword-only eager_start argument allows specifying if the task should execute eagerly during the call to create_task, or be scheduled later. If eager_start is not passed the mode set by loop.set_task_factory() will be used.

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The eager_start keyword is not available for asyncio.create_task() in Python 3.11, where the signature is defined as asyncio.create_task(coro, *, name=None, context=None) (S1). In Python 3.14, eager_start is a supported keyword-only argument that allows specifying whether the task should execute eagerly during the call to create_task (S2).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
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

#### S2 — py314_asyncio_task_c00006 — Python 3.14 — asyncio_task — Creating tasks

https://docs.python.org/3.14/library/asyncio-task.html

Creating tasks

Source code: Lib/asyncio/tasks.py

asyncio.create_task(coro, *, name=None, context=None, eager_start=None, **kwargs)

Wrap the coro coroutine into a Task and schedule its execution. Return the Task object.

The full function signature is largely the same as that of the Task constructor (or factory) - all of the keyword arguments to this function are passed through to that interface.

An optional keyword-only context argument allows specifying a custom contextvars.Context for the coro to run in. The current context copy is created when no context is provided.

An optional keyword-only eager_start argument allows specifying if the task should execute eagerly during the call to create_task, or be scheduled later. If eager_start is not passed the mode set by loop.set_task_factory() will be used.

The task is executed in the loop returned by get_running_loop(), RuntimeError is raised if there is no running loop in current thread.

Note

asyncio.TaskGroup.create_task() is a new alternative leveraging structural concurrency; it allows for waiting for a group of related tasks with strong safety guarantees.

Important

Save a reference to the result of this function, to avoid a task disappearing mid-execution. The event loop only keeps weak references to tasks. A task that isn’t referenced elsewhere may get garbage collected at

---

## TC14 — conflicting

Question: Does sqlite3.connect() expose an autocommit argument in Python 3.11 and 3.14?

Reference answer: No in 3.11; 3.14 exposes autocommit, defaulting to LEGACY_TRANSACTION_CONTROL.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old connect signature
  - https://docs.python.org/3.11/library/sqlite3.html#sqlite3.connect — sqlite3.connect(database, timeout=5.0, detect_types=0, isolation_level='DEFERRED', check_same_thread=True, factory=sqlite3.Connection, cached_statements=128, uri=False)
- New connect signature
  - https://docs.python.org/3.14/library/sqlite3.html#sqlite3.connect — sqlite3.connect(database, timeout=5.0, detect_types=0, isolation_level='DEFERRED', check_same_thread=True, factory=sqlite3.Connection, cached_statements=128, uri=False, *, autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The sqlite3.connect() function does not expose an autocommit argument in Python 3.11, as it is not listed in the function signature (S1). In Python 3.14, the function signature includes an autocommit argument, which defaults to sqlite3.LEGACY_TRANSACTION_CONTROL (S2).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_sqlite3_c00008 — Python 3.11 — sqlite3 — Module functions

https://docs.python.org/3.11/library/sqlite3.html

Module functions

sqlite3.connect(database, timeout=5.0, detect_types=0, isolation_level='DEFERRED', check_same_thread=True, factory=sqlite3.Connection, cached_statements=128, uri=False)

Open a connection to an SQLite database.

Parameters:

database (path-like object) – The path to the database file to be opened. You can pass ":memory:" to create an SQLite database existing only in memory, and open a connection to it.

timeout (float) – How many seconds the connection should wait before raising an OperationalError when a table is locked. If another connection opens a transaction to modify a table, that table will be locked until the transaction is committed. Default five seconds.

detect_types (int) – Control whether and how data types not natively supported by SQLite are looked up to be converted to Python types, using the converters registered with register_converter(). Set it to any combination (using |, bitwise or) of PARSE_DECLTYPES and PARSE_COLNAMES to enable this. Column names takes precedence over declared types if both flags are set. Types cannot be detected for generated fields (for example max(data)), even when the detect_types parameter is set; str will be returned instead. By default (0), type detection is disabled.

isolation_level (str | None) – The isolation_level of the connection, controlling whether and how transactions are implicitly opened. Can be "DEFERRED" (default),

#### S2 — py314_sqlite3_c00009 — Python 3.14 — sqlite3 — Module functions

https://docs.python.org/3.14/library/sqlite3.html

Module functions

sqlite3.connect(database, timeout=5.0, detect_types=0, isolation_level='DEFERRED', check_same_thread=True, factory=sqlite3.Connection, cached_statements=128, uri=False, *, autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)

Open a connection to an SQLite database.

Parameters:

database (path-like object) – The path to the database file to be opened. You can pass ":memory:" to create an SQLite database existing only in memory, and open a connection to it.

timeout (float) – How many seconds the connection should wait before raising an OperationalError when a table is locked. If another connection opens a transaction to modify a table, that table will be locked until the transaction is committed. Default five seconds.

detect_types (int) – Control whether and how data types not natively supported by SQLite are looked up to be converted to Python types, using the converters registered with register_converter(). Set it to any combination (using |, bitwise or) of PARSE_DECLTYPES and PARSE_COLNAMES to enable this. Column names take precedence over declared types if both flags are set. By default (0), type detection is disabled.

isolation_level (str | None) – Control legacy transaction handling behaviour. See Connection.isolation_level and Transaction control via the isolation_level attribute for more information. Can be "DEFERRED" (default), "EXCLUSIVE" or "IMMEDIATE"; or None to disable opening transactions implicitly. Has no effect unless Connection.autocommit is

---

## TC15 — conflicting

Question: Does typing.get_type_hints() accept a format keyword in Python 3.11 and 3.14?

Reference answer: The 3.11 signature lacks format; the 3.14 signature accepts format=Format.VALUE.

Expected behaviour: explain_version_dependent_difference

Missing information: []

Reviewed evidence requirements:
- Old get_type_hints signature
  - https://docs.python.org/3.11/library/typing.html#typing.get_type_hints — typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False)
- New format keyword
  - https://docs.python.org/3.14/library/typing.html#typing.get_type_hints — typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False, *, format=Format.VALUE)

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The typing.get_type_hints() function does not accept a format keyword in Python 3.11, where the signature is defined as typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False). In Python 3.14, the function signature has been updated to include a format keyword, defined as typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False, *, format=Format.VALUE).",
  "status": "conflicting_information",
  "citations": [
    "S1",
    "S2"
  ],
  "missing_information": []
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

#### S1 — py311_typing_c00079 — Python 3.11 — typing — Introspection helpers

https://docs.python.org/3.11/library/typing.html

Introspection helpers

typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False)

Return a dictionary containing type hints for a function, method, module or class object.

This is often the same as obj.__annotations__. In addition, forward references encoded as string literals are handled by evaluating them in globals and locals namespaces. For a class C, return a dictionary constructed by merging all the __annotations__ along C.__mro__ in reverse order.

The function recursively replaces all Annotated[T, ...] with T, unless include_extras is set to True (see Annotated for more information). For example:

class Student(NamedTuple):
    name: Annotated[str, 'some marker']

assert get_type_hints(Student) == {'name': str}
assert get_type_hints(Student, include_extras=False) == {'name': str}
assert get_type_hints(Student, include_extras=True) == {
    'name': Annotated[str, 'some marker']
}

Note

get_type_hints() does not work with imported type aliases that include forward references. Enabling postponed evaluation of annotations (PEP 563) may remove the need for most forward references.

Changed in version 3.9: Added include_extras parameter as part of PEP 593. See the documentation on Annotated for more information.

Changed in version 3.11: Previously, Optional[t] was added for function and method annotations if a default value equal to None was set. Now the annotation is returned unchanged.

typing.get_origin(tp)

Get the unsubscripted version of a type: for a typing object

#### S2 — py314_typing_c00098 — Python 3.14 — typing — Introspection helpers

https://docs.python.org/3.14/library/typing.html

Introspection helpers

typing.get_type_hints(obj, globalns=None, localns=None, include_extras=False, *, format=Format.VALUE)

Return a dictionary containing type hints for a function, method, module, class object, or other callable object.

This is often the same as annotationlib.get_annotations(), but this function makes the following changes to the annotations dictionary:

Forward references encoded as string literals or ForwardRef objects are handled by evaluating them in globalns, localns, and (where applicable) obj’s type parameter namespace. If globalns or localns is not given, appropriate namespace dictionaries are inferred from obj.

None is replaced with types.NoneType.

If @no_type_check has been applied to obj, an empty dictionary is returned.

If obj is a class C, the function returns a dictionary that merges annotations from C’s base classes with those on C directly. This is done by traversing C.__mro__ and iteratively combining annotations of each base class. Annotations on classes appearing earlier in the method resolution order always take precedence over annotations on classes appearing later in the method resolution order.

The function recursively replaces all occurrences of Annotated[T, ...], Required[T], NotRequired[T], and ReadOnly[T] with T, unless include_extras is set to True (see Annotated for more information).

Caution

This function may execute arbitrary code contained in annotations. See Security implications of introspecting

---
