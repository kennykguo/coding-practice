`timescale 1ns/1ps
module sync_fifo #(
    parameter DEPTH = 4
) (
    input logic clk, rst,
    input logic in_valid,
    output logic in_ready,
    input logic [7:0] in_data,
    output logic out_valid,
    input logic out_ready,
    output logic [7:0] out_data
);
    // DEPTH is 1..8. Head read is combinational; no empty bypass.
    logic [7:0] mem [0:DEPTH-1];
    logic [2:0] rd_ptr, wr_ptr;
    logic [3:0] count;
    logic push, pop;
    localparam [2:0] LAST_ADDR = DEPTH - 1;
    localparam [3:0] FULL_COUNT = DEPTH;
    assign out_valid = (count != 4'd0);
    assign out_data = mem[rd_ptr];
    assign pop = out_valid && out_ready;
    assign in_ready = (count < FULL_COUNT) || pop;
    assign push = in_valid && in_ready;

    always_ff @(posedge clk) begin
        if (rst) begin
            rd_ptr <= 3'd0;
            wr_ptr <= 3'd0;
            count <= 4'd0;
        end else begin
            if (push) begin
                mem[wr_ptr] <= in_data;
                if (wr_ptr == LAST_ADDR) begin
                    wr_ptr <= 3'd0;
                end else begin
                    wr_ptr <= wr_ptr + 3'd1;
                end
            end
            if (pop) begin
                if (rd_ptr == LAST_ADDR) begin
                    rd_ptr <= 3'd0;
                end else begin
                    rd_ptr <= rd_ptr + 3'd1;
                end
            end
            if (push && !pop) begin
                count <= count + 4'd1;
            end else if (pop && !push) begin
                count <= count - 4'd1;
            end
            // With both events or neither event, count holds.
        end
    end
endmodule
