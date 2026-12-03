class BufferedReader:
    def __init__(self, read4):
        """read4() returns the next 1-4 chars of the file as a str, or "" at end of file."""
        self.read4 = read4
        self.buffer = ""

    def read(self, n: int) -> str:
        """Return the next n chars (fewer only at end of file)."""
        res = ""
        # is buffer empty?
        if self.buffer != "":
           # how many characters in the buffer?
           if n < len(self.buffer):
               res += self.buffer[:n]
               self.buffer = self.buffer [n:]
               return res

           n-= len(self.buffer)
           res += self.buffer
           self.buffer = "" # empty the buffer

        if n == 0:
           return res
 
        
        # multiple levels of edge cases here
        # how many chars did read4 return?
        while n >= 4:
           cur = self.read4() # read from the file
           n -= 4 # decrement
           res += cur # add to result string
           if len(cur) != 4: # how many chars did we read?
              # reached end of file, return
              return res
        
        if n == 0:
            return res

        # n from 1 to 3 now

        # check if we have remaining values left
        cur = self.read4() # can be 0 to 4
        if len(cur) <= n: # reached end of file, just add what's left
             return res + cur # return anyways
        else: # did not reach end of file, have to buffer remaining values
             # buffer the remaining val
             self.buffer += cur[n:]
             return res + cur[0:n]
        
        

    def read_line(self) -> str:
        cur = self.read(1)
        res = ""
        res += cur
        while cur != "" and cur != "\n":
           cur = self.read(1)
           res += cur
        
        return res
