@echo off
REM turn off command-echo clutter

echo Starting all clem runs...

REM Run each clem command, continue even if it fails
call clem run -g get_to_the_point -m gpt-4-1106-vision-preview gpt-4-1106-vision-preview || echo failed
call clem run -g get_to_the_point -m gpt-4o-2024-05-13 gpt-4o-2024-05-13 || echo failed
call clem run -g get_to_the_point -m gpt-4o-2024-08-06 gpt-4o-2024-08-06 || echo failed
call clem run -g get_to_the_point -m gpt-4o-mini-2024-07-18 gpt-4o-mini-2024-07-18 || echo failed
call clem run -g get_to_the_point -m gpt-4-turbo-2024-04-09 gpt-4-turbo-2024-04-09 || echo failed
call clem run -g get_to_the_point -m gpt-4-1106-preview gpt-4-1106-preview || echo failed
call clem run -g get_to_the_point -m gpt-4-0125-preview gpt-4-0125-preview || echo failed
call clem run -g get_to_the_point -m o1-2024-12-17 o1-2024-12-17 || echo failed
call clem run -g get_to_the_point -m o1-preview-2024-09-12 o1-preview-2024-09-12 || echo failed
call clem run -g get_to_the_point -m o1-mini-2024-09-12 o1-mini-2024-09-12 || echo failed
call clem run -g get_to_the_point -m o3-mini-2025-01-31 o3-mini-2025-01-31 || echo failed
call clem run -g get_to_the_point -m gpt-3.5-turbo-0125 gpt-3.5-turbo-0125 || echo failed
call clem run -g get_to_the_point -m gpt-4-0613 gpt-4-0613 || echo failed
call clem run -g get_to_the_point -m gpt-4-0314 gpt-4-0314 || echo failed
call clem run -g get_to_the_point -m gpt-3.5-turbo-1106 gpt-3.5-turbo-1106 || echo failed
call clem run -g get_to_the_point -m gpt-3.5-turbo-0613 gpt-3.5-turbo-0613 || echo failed

echo.
echo All runs attempted. Now transcribing, scoring, and evaluating...

REM Always do these at the end
call clem transcribe
call clem score
call clem eval

echo Done!
pause
