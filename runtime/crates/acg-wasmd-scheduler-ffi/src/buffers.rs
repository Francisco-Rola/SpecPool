//! Buffer conversion and ownership at the C ABI boundary.
use super::AcgByteBuffer;
use std::slice;

/// # Safety
/// For a non-null pointer and 0 < len <= isize::MAX, ptr must address one allocation
/// readable and immutable for the full lifetime of the returned slice.
pub(super) unsafe fn read_input<'a>(ptr: *const u8, len: usize) -> Result<&'a [u8], String> {
    if len > isize::MAX as usize {
        return Err("JSON input exceeds slice limit".to_owned());
    }
    if ptr.is_null() && len != 0 {
        return Err("null JSON pointer with non-zero length".to_owned());
    }
    if len == 0 {
        return Ok(&[]);
    }
    // SAFETY: the caller promises a readable input allocation for the duration of the call.
    Ok(unsafe { slice::from_raw_parts(ptr, len) })
}

fn buffer_from_vec(mut value: Vec<u8>) -> AcgByteBuffer {
    let buffer = AcgByteBuffer {
        ptr: value.as_mut_ptr(),
        len: value.len(),
        cap: value.capacity(),
    };
    std::mem::forget(value);
    buffer
}

pub(super) unsafe fn set_buffer(out: *mut AcgByteBuffer, value: Vec<u8>) {
    if !out.is_null() {
        // SAFETY: caller supplied a writable out pointer.
        unsafe { *out = buffer_from_vec(value) };
    }
}

pub(super) unsafe fn set_error(out: *mut AcgByteBuffer, message: impl Into<String>) {
    unsafe { set_buffer(out, message.into().into_bytes()) };
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::ptr;

    #[test]
    fn input_bounds_are_checked_before_borrow() {
        // SAFETY: null inputs are never dereferenced. The oversized slice is
        // rejected before construction, even with a non-null pointer.
        unsafe {
            assert!(read_input(ptr::null(), 0).unwrap().is_empty());
            assert!(read_input(ptr::null(), 1).is_err());
            assert!(read_input(b"x".as_ptr(), usize::MAX).is_err());
        }
    }

    #[test]
    fn malformed_configuration_returns_owned_error_buffer() {
        let mut error = AcgByteBuffer::default();
        let bad = b"{";
        // SAFETY: the input lives through new and error is exclusively borrowed.
        let handle = unsafe { crate::acg_wasmd_scheduler_new(bad.as_ptr(), bad.len(), &mut error) };
        assert!(handle.is_null());
        assert!(!error.ptr.is_null() && error.len > 0 && error.len <= error.cap);
        // SAFETY: consume the exact allocation returned by new once.
        unsafe { crate::acg_wasmd_scheduler_buffer_free(error) }
    }
}
