# Aider usage

### Q1. What ideas did Aider have for reading the addresses.csv.gz file, and why did you select the approach that you did?

```
Aider suggested using either Python’s built-in gzip and csv modules or using pandas to read the file directly.  
I chose gzip and csv because it was simpler, didn’t need extra libraries, and gave me full control over how the data was read and stored.  
It was also better for keeping the project lightweight.
```

### Q2. When you asked Aider to generate a test program to make sure your part 1 is correct, what exactly was the test program evaluating?

```
The test program was checking that the dataset server actually worked.  
It connected over gRPC, sent a ZIP code and limit, and made sure the server responded with the right number of addresses in order.  
Basically it confirmed that the proto file, server setup, and data loading were all working together.
```

### Q3. What suggestions did Aider have for improving the efficiency of your code, and did you agree with them?

```
Aider suggested speeding things up by keeping pre-sorted data in memory, reusing gRPC channels, and using more worker threads.  
I agreed these would help if this were a bigger or real system, but the simpler version was good enough for this project.
```

Agreeing doesn't mean you actually have to do them for this project (you just think they would be good ideas if this were a real project.
