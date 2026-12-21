# Format review before implementation

* [Inspect AI tasks](https://inspect.aisi.org.uk/tasks.html) separate datasets, solvers and scorers. Adopt that separation and retain per-attempt evidence like [Inspect logs](https://inspect.aisi.org.uk/log-files.html). A pack should be usable without importing a solver runtime.
* [promptfoo test cases](https://www.promptfoo.dev/docs/configuration/test-cases/) pair variables with assertions, metadata and repeat counts. Use declarative lists of checks and indexed repeats. Keep each outcome separate so that skipped checks and reviewer disagreement remain visible.
* [Terminal-Bench](https://www.tbench.ai/news/announcement?full=1) groups instructions, environment, solution and tests by task. Keep this directory boundary and separate grader controls from visible inputs. A local Swift package suffices for these trusted fixtures. Running candidate code still requires isolation when untrusted.

Use a small versioned JSON interchange for external commands and saved results. These conventions are adaptations, with no claim of native file compatibility. The local layer needs to bind imported evidence to frozen inputs, reject confounded comparisons, randomize blind review and track repair minutes and repeated ratings across harnesses. Keep native logs optional and outside the blind view.
