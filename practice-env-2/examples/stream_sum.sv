`timescale 1ns/1ps
module stream_sum (
    input logic clk, rst, start,
    input logic [4:0] command_count,
    input logic in_valid,
    output logic in_ready,
    input logic [7:0] in_data,
    output logic busy, done,
    output logic [15:0] sum
);
    localparam IDLE = 2'd0;
    localparam RUN = 2'd1;
    localparam DONE = 2'd2;
    logic [1:0] state, next_state;
    logic [4:0] left;
    logic [15:0] data_extended;
    assign data_extended = in_data;
    assign in_ready = (state == RUN);
    assign busy = (state != IDLE);
    assign done = (state == DONE);

    always_comb begin
        next_state = state;
        case (state)
            IDLE: begin
                if (start) begin
                    if (command_count == 5'd0) begin
                        next_state = DONE;
                    end else begin
                        next_state = RUN;
                    end
                end
            end
            RUN: begin
                if (in_valid && in_ready && left == 5'd1) begin
                    next_state = DONE;
                end
            end
            DONE: next_state = IDLE;
            default: next_state = IDLE;
        endcase
    end

    always_ff @(posedge clk) begin
        if (rst) begin
            state <= IDLE;
            left <= 5'd0;
            sum <= 16'd0;
        end else begin
            state <= next_state;
            if (state == IDLE && start) begin
                left <= command_count;
                sum <= 16'd0;
            end else if (state == RUN && in_valid && in_ready) begin
                sum <= sum + data_extended;
                left <= left - 5'd1;
            end
        end
    end
endmodule
