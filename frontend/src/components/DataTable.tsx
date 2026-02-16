import { Box } from "@mui/material";
import {
  DataGrid,
  type GridColDef,
  GridToolbar,
  type GridRowId,
  type GridSortModel,
  type GridValidRowModel
} from "@mui/x-data-grid";

export type TableState = {
  page: number;
  pageSize: number;
  sort?: string;
};

type DataTableProps<T extends GridValidRowModel> = {
  rows: T[];
  columns: GridColDef<T>[];
  total: number;
  loading: boolean;
  state: TableState;
  onStateChange: (next: TableState) => void;
  getRowId: (row: T) => GridRowId;
  height?: number;
};

function toSortParam(sortModel: GridSortModel): string | undefined {
  if (!sortModel.length) return undefined;
  const [{ field, sort }] = sortModel;
  if (!sort) return undefined;
  return `${field}:${sort}`;
}

export function DataTable<T extends GridValidRowModel>({
  rows,
  columns,
  total,
  loading,
  state,
  onStateChange,
  getRowId,
  height = 520
}: DataTableProps<T>) {
  return (
    <Box sx={{ height, width: "100%" }}>
      <DataGrid
        rows={rows}
        columns={columns}
        rowCount={total}
        loading={loading}
        getRowId={getRowId}
        paginationMode="server"
        sortingMode="server"
        pageSizeOptions={[10, 25, 50]}
        paginationModel={{ page: Math.max(state.page - 1, 0), pageSize: state.pageSize }}
        onPaginationModelChange={(model) =>
          onStateChange({
            ...state,
            page: model.page + 1,
            pageSize: model.pageSize
          })
        }
        onSortModelChange={(model) =>
          onStateChange({
            ...state,
            sort: toSortParam(model)
          })
        }
        slots={{ toolbar: GridToolbar }}
        disableRowSelectionOnClick
        sx={{
          "& .MuiDataGrid-columnHeaders": { backgroundColor: "rgba(15,23,42,0.04)" },
          "& .MuiDataGrid-row:hover": { backgroundColor: "rgba(11,95,174,0.06)" },
          "& .MuiDataGrid-cell:focus, & .MuiDataGrid-cell:focus-within": { outline: "none" }
        }}
      />
    </Box>
  );
}
